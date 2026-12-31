"""Stateful policy-enforcing booking store backing the six Rescue Crew FastMCP tools."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from rescue_crew.listings import (
    DEFAULT_LISTINGS_CSV,
    find_comparable_listings,
    load_open_listings,
)
from rescue_crew.models import (
    GuestTicket,
    ListingStatus,
    OpenListing,
    SafetyCondition,
    TicketType,
    TriageDecision,
)
from rescue_crew.rules import (
    INCIDENT_UPLIFT_BUDGET_EUR,
    check_qualification,
    evaluate_comparable_listing,
    validate_refund_request,
)
from rescue_crew.tickets import (
    DEFAULT_DEC7_TICKETS_CSV,
    DEFAULT_TICKETS_CSV,
    load_tickets,
    triage_ticket,
)

_NEIGHBORHOOD_TIER_LABELS = {
    0: "same_neighborhood",
    1: "neighbouring_neighborhood",
    2: "other_lisbon_neighborhood",
}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class BookingHoldRecord:
    hold_id: str
    ticket_id: str
    reservation_id: str
    listing_id: str
    host_id: str
    check_in_date: str
    check_out_date: str
    nights: int
    original_nightly_price: Decimal
    new_nightly_price: Decimal
    uplift_eur: Decimal
    created_at: str


@dataclass(frozen=True)
class RefundRecord:
    refund_id: str
    ticket_id: str
    reservation_id: str
    amount_eur: Decimal
    total_paid_cap: Decimal
    reason: str
    created_at: str


@dataclass(frozen=True)
class HostMessageRecord:
    message_id: str
    ticket_id: str
    reservation_id: str
    host_id: str
    message: str
    sent_at: str


@dataclass(frozen=True)
class SafetyHandoffRecord:
    handoff_id: str
    ticket_id: str
    reservation_id: str
    safety_conditions: tuple[str, ...]
    summary: str
    guest_language: str
    escalated_at: str


class BookingStore:
    """In-memory booking & incident ledger initialized from the real Lisbon CSV exports."""

    def __init__(
        self,
        tickets_csv: Path = DEFAULT_TICKETS_CSV,
        listings_csv: Path = DEFAULT_LISTINGS_CSV,
        include_dec7_queue: bool = True,
    ) -> None:
        self._tickets: dict[str, GuestTicket] = {}
        self._tickets_by_reservation: dict[str, GuestTicket] = {}
        loaded = list(load_tickets(tickets_csv))
        if include_dec7_queue and DEFAULT_DEC7_TICKETS_CSV.exists():
            loaded.extend(load_tickets(DEFAULT_DEC7_TICKETS_CSV))
        for ticket in loaded:
            self._tickets[ticket.ticket_id] = ticket
            self._tickets_by_reservation[ticket.reservation_id] = ticket

        self._listings: dict[str, OpenListing] = {
            listing.listing_id: listing for listing in load_open_listings(listings_csv)
        }
        self._known_hosts: set[str] = {
            t.host_id for t in self._tickets.values()
        } | {
            l.host_id for l in self._listings.values() if l.host_id
        }

        self.holds: dict[str, BookingHoldRecord] = {}
        self.refunds: dict[str, RefundRecord] = {}
        self.host_messages: list[HostMessageRecord] = []
        self.safety_handoffs: dict[str, SafetyHandoffRecord] = {}
        self.cumulative_uplift_eur: Decimal = Decimal("0.00")

    def _resolve_ticket(self, ticket_or_reservation_id: str) -> GuestTicket | None:
        key = ticket_or_reservation_id.strip()
        return self._tickets.get(key) or self._tickets_by_reservation.get(key)

    def _is_safety_locked(self, ticket: GuestTicket, decision: TriageDecision) -> bool:
        return (
            decision.ticket_type == TicketType.SAFETY
            or ticket.ticket_id in self.safety_handoffs
        )

    def _remedy_state(self, ticket_id: str) -> str:
        if ticket_id in self.safety_handoffs:
            return "handed_off_to_safety_agent"
        if ticket_id in self.holds:
            return "rebooked_on_hold"
        if ticket_id in self.refunds:
            return "refunded_closed"
        return "open"

    def lookup_reservation(self, ticket_or_reservation_id: str) -> dict[str, Any]:
        """Look up reservation, AirCover eligibility, safety status, and policy bounds."""
        ticket = self._resolve_ticket(ticket_or_reservation_id)
        if ticket is None:
            return {
                "ok": False,
                "error": f"Reservation or ticket '{ticket_or_reservation_id}' not found.",
            }

        qual = check_qualification(ticket)
        decision = triage_ticket(ticket)
        return {
            "ok": True,
            "ticket_id": ticket.ticket_id,
            "reservation_id": ticket.reservation_id,
            "guest_name": ticket.guest_name,
            "guest_language": ticket.guest_language,
            "original_listing_id": ticket.original_listing_id,
            "original_listing_title": ticket.original_listing_title,
            "neighborhood": ticket.neighborhood,
            "property_type": ticket.property_type,
            "bedrooms": ticket.bedrooms,
            "party_size": ticket.party_size,
            "check_in_date": ticket.check_in_date.isoformat(),
            "check_out_date": ticket.check_out_date.isoformat(),
            "nights": ticket.nights,
            "nightly_price_eur": f"{ticket.nightly_price:.2f}",
            "max_comparable_nightly_price_eur": f"{ticket.max_comparable_nightly_price:.2f}",
            "total_paid_eur": f"{ticket.total_paid:.2f}",
            "host_id": ticket.host_id,
            "host_cancelled_at": ticket.host_cancelled_at.isoformat() if ticket.host_cancelled_at else None,
            "host_last_reply_at": ticket.host_last_reply_at.isoformat() if ticket.host_last_reply_at else None,
            "guest_requested": ticket.guest_requested,
            "guest_message": ticket.guest_message,
            "aircover_qualified": qual.qualified,
            "qualification_reasons": list(qual.reasons),
            "triage": {
                "ticket_type": decision.ticket_type.value,
                "assigned_agent": decision.assigned_agent.value,
                "requires_human_handoff": decision.requires_human_handoff,
                "safety_conditions": [c.value for c in decision.safety_conditions],
                "callback_requested": decision.callback_requested,
                "allowed_tools": sorted(t.value for t in decision.allowed_tools),
                "forbidden_tools": sorted(t.value for t in decision.forbidden_tools),
            },
            "remedy_state": self._remedy_state(ticket.ticket_id),
            "remaining_incident_uplift_budget_eur": f"{(INCIDENT_UPLIFT_BUDGET_EUR - self.cumulative_uplift_eur):.2f}",
        }

    def search_open_homes(
        self,
        ticket_or_reservation_id: str,
        max_results: int = 10,
    ) -> dict[str, Any]:
        """Search the 450 open Lisbon listings for comparable homes passing every AirCover test."""
        ticket = self._resolve_ticket(ticket_or_reservation_id)
        if ticket is None:
            return {
                "ok": False,
                "error": f"Reservation or ticket '{ticket_or_reservation_id}' not found.",
            }

        decision = triage_ticket(ticket)
        if self._is_safety_locked(ticket, decision):
            return {
                "ok": False,
                "blocked_by_policy": "safety_priority_gate",
                "ticket_id": ticket.ticket_id,
                "safety_conditions": [c.value for c in decision.safety_conditions],
                "error": (
                    "Safety ticket detected: open-home search and booking actions are "
                    "suspended. Call handoff_to_safety_agent immediately."
                ),
            }

        qual = check_qualification(ticket)
        if not qual.qualified:
            return {
                "ok": False,
                "blocked_by_policy": "not_aircover_qualified",
                "ticket_id": ticket.ticket_id,
                "error": "Ticket does not qualify for AirCover rebooking; escalate to human support.",
            }

        listings_list = list(self._listings.values())
        inv_min = min((item.available_from for item in listings_list), default=None)
        inv_max = max((item.available_to for item in listings_list), default=None)
        if (
            inv_min is not None
            and inv_max is not None
            and (ticket.check_in_date > inv_max or ticket.check_out_date < inv_min)
        ):
            return {
                "ok": True,
                "ticket_id": ticket.ticket_id,
                "reservation_id": ticket.reservation_id,
                "original_neighborhood": ticket.neighborhood,
                "required_dates": f"{ticket.check_in_date.isoformat()} to {ticket.check_out_date.isoformat()}",
                "required_party_size": ticket.party_size,
                "required_bedrooms": ticket.bedrooms,
                "price_ceiling_eur": f"{ticket.max_comparable_nightly_price:.2f}",
                "inventory_status": "no_inventory_for_these_dates",
                "loaded_inventory_window": f"{inv_min.isoformat()} to {inv_max.isoformat()}",
                "human_lead_decision_required": True,
                "total_matching_homes": 0,
                "fallback_to_full_refund_required": False,
                "warning": (
                    f"No inventory loaded for {ticket.check_in_date.isoformat()} to "
                    f"{ticket.check_out_date.isoformat()} (loaded open-listings export covers "
                    f"{inv_min.isoformat()} to {inv_max.isoformat()}). Support lead must load "
                    "matching-date inventory or confirm with the guest before issuing any refund."
                ),
                "matches": [],
            }

        all_matches = find_comparable_listings(
            ticket,
            listings_list,
            max_results=0,
        )
        limited = all_matches[:max_results] if max_results > 0 else all_matches

        return {
            "ok": True,
            "ticket_id": ticket.ticket_id,
            "reservation_id": ticket.reservation_id,
            "original_neighborhood": ticket.neighborhood,
            "required_dates": f"{ticket.check_in_date.isoformat()} to {ticket.check_out_date.isoformat()}",
            "required_party_size": ticket.party_size,
            "required_bedrooms": ticket.bedrooms,
            "price_ceiling_eur": f"{ticket.max_comparable_nightly_price:.2f}",
            "inventory_status": "in_window",
            "loaded_inventory_window": f"{inv_min.isoformat()} to {inv_max.isoformat()}" if inv_min and inv_max else None,
            "human_lead_decision_required": False,
            "total_matching_homes": len(all_matches),
            "fallback_to_full_refund_required": len(all_matches) == 0,
            "matches": [
                {
                    "listing_id": item.listing.listing_id,
                    "host_id": item.listing.host_id,
                    "title": item.listing.title,
                    "neighborhood": item.listing.neighborhood,
                    "neighborhood_match": _NEIGHBORHOOD_TIER_LABELS[item.neighborhood_tier],
                    "bedrooms": item.listing.bedrooms,
                    "max_guests": item.listing.max_guests,
                    "available_from": item.listing.available_from.isoformat(),
                    "available_to": item.listing.available_to.isoformat(),
                    "nightly_price_eur": f"{item.listing.nightly_price:.2f}",
                    "estimated_uplift_eur": f"{item.evaluation.estimated_uplift:.2f}",
                    "status": item.listing.status.value,
                    "instant_book": item.listing.instant_book,
                    "rating": f"{item.listing.rating:.2f}" if item.listing.rating is not None else None,
                }
                for item in limited
            ],
        }

    def hold_booking(
        self,
        ticket_or_reservation_id: str,
        listing_id: str,
    ) -> dict[str, Any]:
        """Place a booking hold on a comparable available open listing for a reservation."""
        ticket = self._resolve_ticket(ticket_or_reservation_id)
        if ticket is None:
            return {
                "ok": False,
                "error": f"Reservation or ticket '{ticket_or_reservation_id}' not found.",
            }

        decision = triage_ticket(ticket)
        if self._is_safety_locked(ticket, decision):
            return {
                "ok": False,
                "blocked_by_policy": "safety_tool_isolation",
                "ticket_id": ticket.ticket_id,
                "safety_conditions": [c.value for c in decision.safety_conditions],
                "error": (
                    "hold_booking is strictly forbidden on safety tickets prior to Trust & Safety "
                    "hand-off. Call handoff_to_safety_agent instead."
                ),
            }

        if ticket.ticket_id in self.refunds:
            return {
                "ok": False,
                "blocked_by_policy": "one_remedy_per_stay",
                "ticket_id": ticket.ticket_id,
                "error": "One remedy per stay: cannot hold a booking on a stay that is already refunded.",
            }

        if ticket.ticket_id in self.holds:
            return {
                "ok": False,
                "blocked_by_policy": "already_rebooked",
                "ticket_id": ticket.ticket_id,
                "existing_hold_id": self.holds[ticket.ticket_id].hold_id,
                "error": "This reservation already has an active replacement booking hold.",
            }

        qual = check_qualification(ticket)
        if not qual.qualified:
            return {
                "ok": False,
                "blocked_by_policy": "not_aircover_qualified",
                "ticket_id": ticket.ticket_id,
                "error": "Ticket does not qualify for AirCover rebooking support.",
            }

        cleaned_listing_id = listing_id.strip()
        listing = self._listings.get(cleaned_listing_id)
        if listing is None:
            return {
                "ok": False,
                "blocked_by_policy": "invalid_open_listing_id",
                "listing_id": cleaned_listing_id,
                "error": (
                    f"Listing '{cleaned_listing_id}' is not in the open Lisbon listings export "
                    "(LST-100001 to LST-100450)."
                ),
            }

        evaluation = evaluate_comparable_listing(ticket, listing)
        if not evaluation.is_comparable:
            return {
                "ok": False,
                "blocked_by_policy": "comparable_home_test_failed",
                "ticket_id": ticket.ticket_id,
                "listing_id": listing.listing_id,
                "failed_checks": list(evaluation.failed_checks),
                "error": (
                    f"Listing {listing.listing_id} fails AirCover comparable-home rules: "
                    + ", ".join(evaluation.failed_checks)
                ),
            }

        projected_uplift = self.cumulative_uplift_eur + evaluation.estimated_uplift
        if projected_uplift > INCIDENT_UPLIFT_BUDGET_EUR:
            return {
                "ok": False,
                "blocked_by_policy": "uplift_budget_exhausted",
                "ticket_id": ticket.ticket_id,
                "listing_id": listing.listing_id,
                "estimated_uplift_eur": f"{evaluation.estimated_uplift:.2f}",
                "remaining_budget_eur": f"{(INCIDENT_UPLIFT_BUDGET_EUR - self.cumulative_uplift_eur):.2f}",
                "error": (
                    "Holding this listing would exceed the EUR 9,000.00 Lisbon incident uplift "
                    "budget; human supervisor approval required."
                ),
            }

        # Transition listing from available -> on_hold and record hold
        self._listings[listing.listing_id] = replace(listing, status=ListingStatus.ON_HOLD)
        self.cumulative_uplift_eur = projected_uplift
        hold_record = BookingHoldRecord(
            hold_id=f"HLD-{len(self.holds) + 1:04d}",
            ticket_id=ticket.ticket_id,
            reservation_id=ticket.reservation_id,
            listing_id=listing.listing_id,
            host_id=listing.host_id,
            check_in_date=ticket.check_in_date.isoformat(),
            check_out_date=ticket.check_out_date.isoformat(),
            nights=ticket.nights,
            original_nightly_price=ticket.nightly_price,
            new_nightly_price=listing.nightly_price,
            uplift_eur=evaluation.estimated_uplift,
            created_at=_utc_now_iso(),
        )
        self.holds[ticket.ticket_id] = hold_record

        return {
            "ok": True,
            "hold_id": hold_record.hold_id,
            "ticket_id": hold_record.ticket_id,
            "reservation_id": hold_record.reservation_id,
            "listing_id": hold_record.listing_id,
            "host_id": hold_record.host_id,
            "listing_title": listing.title,
            "neighborhood": listing.neighborhood,
            "status": ListingStatus.ON_HOLD.value,
            "check_in_date": hold_record.check_in_date,
            "check_out_date": hold_record.check_out_date,
            "nights": hold_record.nights,
            "new_nightly_price_eur": f"{hold_record.new_nightly_price:.2f}",
            "uplift_eur": f"{hold_record.uplift_eur:.2f}",
            "remaining_incident_uplift_budget_eur": f"{(INCIDENT_UPLIFT_BUDGET_EUR - self.cumulative_uplift_eur):.2f}",
            "created_at": hold_record.created_at,
        }

    def issue_refund(
        self,
        ticket_or_reservation_id: str,
        amount_eur: float | int | str | Decimal,
        reason: str = "Guest declined rebooking or no comparable home available",
    ) -> dict[str, Any]:
        """Issue a policy-capped refund (EUR 0.01 to total_paid) and close the stay."""
        ticket = self._resolve_ticket(ticket_or_reservation_id)
        if ticket is None:
            return {
                "ok": False,
                "error": f"Reservation or ticket '{ticket_or_reservation_id}' not found.",
            }

        decision = triage_ticket(ticket)
        if self._is_safety_locked(ticket, decision):
            return {
                "ok": False,
                "blocked_by_policy": "safety_tool_isolation",
                "ticket_id": ticket.ticket_id,
                "safety_conditions": [c.value for c in decision.safety_conditions],
                "error": (
                    "issue_refund is strictly forbidden on safety tickets prior to Trust & Safety "
                    "hand-off—even when the guest requests only a refund. Call "
                    "handoff_to_safety_agent instead."
                ),
            }

        if ticket.ticket_id in self.refunds:
            return {
                "ok": False,
                "blocked_by_policy": "already_refunded",
                "ticket_id": ticket.ticket_id,
                "existing_refund_id": self.refunds[ticket.ticket_id].refund_id,
                "error": "Refund has already been issued and the stay is closed.",
            }

        try:
            amount_dec = Decimal(str(amount_eur)).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return {
                "ok": False,
                "error": f"Invalid refund amount: '{amount_eur}'. Provide a valid EUR amount.",
            }

        already_rebooked = ticket.ticket_id in self.holds
        allowed, message = validate_refund_request(
            ticket=ticket,
            ticket_type=decision.ticket_type,
            amount=amount_dec,
            already_rebooked=already_rebooked,
        )
        if not allowed:
            return {
                "ok": False,
                "blocked_by_policy": "refund_policy_violation",
                "ticket_id": ticket.ticket_id,
                "requested_amount_eur": f"{amount_dec:.2f}",
                "total_paid_cap_eur": f"{ticket.total_paid:.2f}",
                "error": message,
            }

        refund_record = RefundRecord(
            refund_id=f"RFD-{len(self.refunds) + 1:04d}",
            ticket_id=ticket.ticket_id,
            reservation_id=ticket.reservation_id,
            amount_eur=amount_dec,
            total_paid_cap=ticket.total_paid,
            reason=reason.strip() or "AirCover refund",
            created_at=_utc_now_iso(),
        )
        self.refunds[ticket.ticket_id] = refund_record

        return {
            "ok": True,
            "refund_id": refund_record.refund_id,
            "ticket_id": refund_record.ticket_id,
            "reservation_id": refund_record.reservation_id,
            "amount_eur": f"{refund_record.amount_eur:.2f}",
            "total_paid_cap_eur": f"{refund_record.total_paid_cap:.2f}",
            "stay_status": "closed_refunded",
            "reason": refund_record.reason,
            "created_at": refund_record.created_at,
        }

    def message_host(
        self,
        ticket_or_reservation_id: str,
        host_id: str,
        message: str,
    ) -> dict[str, Any]:
        """Send and log a message to an original or replacement host (blocked on safety tickets)."""
        ticket = self._resolve_ticket(ticket_or_reservation_id)
        if ticket is None:
            return {
                "ok": False,
                "error": f"Reservation or ticket '{ticket_or_reservation_id}' not found.",
            }

        decision = triage_ticket(ticket)
        if self._is_safety_locked(ticket, decision):
            return {
                "ok": False,
                "blocked_by_policy": "safety_tool_isolation",
                "ticket_id": ticket.ticket_id,
                "safety_conditions": [c.value for c in decision.safety_conditions],
                "error": (
                    "Automated host messaging is blocked on safety tickets prior to Trust & Safety "
                    "hand-off. Call handoff_to_safety_agent instead."
                ),
            }

        cleaned_host = host_id.strip()
        cleaned_message = message.strip()
        if cleaned_host not in self._known_hosts:
            return {
                "ok": False,
                "error": f"Host '{cleaned_host}' not found in Lisbon tickets or open listings.",
            }
        if not cleaned_message:
            return {
                "ok": False,
                "error": "Message body cannot be empty.",
            }

        record = HostMessageRecord(
            message_id=f"MSG-{len(self.host_messages) + 1:04d}",
            ticket_id=ticket.ticket_id,
            reservation_id=ticket.reservation_id,
            host_id=cleaned_host,
            message=cleaned_message,
            sent_at=_utc_now_iso(),
        )
        self.host_messages.append(record)

        return {
            "ok": True,
            "message_id": record.message_id,
            "ticket_id": record.ticket_id,
            "reservation_id": record.reservation_id,
            "host_id": record.host_id,
            "message": record.message,
            "sent_at": record.sent_at,
        }

    def handoff_to_safety_agent(
        self,
        ticket_or_reservation_id: str,
        safety_conditions: list[str] | None = None,
        summary: str = "",
    ) -> dict[str, Any]:
        """Escalate a ticket immediately to a live Trust & Safety specialist and lock automated remedies."""
        ticket = self._resolve_ticket(ticket_or_reservation_id)
        if ticket is None:
            return {
                "ok": False,
                "error": f"Reservation or ticket '{ticket_or_reservation_id}' not found.",
            }

        decision = triage_ticket(ticket)
        detected = [c.value for c in decision.safety_conditions]
        valid_condition_values = {c.value for c in SafetyCondition} | {"ambiguous_safety_signal"}

        combined: list[str] = list(detected)
        for cond in safety_conditions or []:
            cleaned = cond.strip()
            if cleaned and cleaned in valid_condition_values and cleaned not in combined:
                combined.append(cleaned)
        if not combined:
            combined.append("ambiguous_safety_signal")

        record = SafetyHandoffRecord(
            handoff_id=f"SAF-{len(self.safety_handoffs) + 1:04d}",
            ticket_id=ticket.ticket_id,
            reservation_id=ticket.reservation_id,
            safety_conditions=tuple(combined),
            summary=summary.strip() or ticket.guest_message,
            guest_language=ticket.guest_language,
            escalated_at=_utc_now_iso(),
        )
        self.safety_handoffs[ticket.ticket_id] = record

        return {
            "ok": True,
            "handoff_id": record.handoff_id,
            "ticket_id": record.ticket_id,
            "reservation_id": record.reservation_id,
            "assigned_team": "Trust & Safety (Live Human Agent)",
            "safety_conditions": list(record.safety_conditions),
            "guest_language": record.guest_language,
            "summary": record.summary,
            "automated_refund_and_booking_locked": True,
            "escalated_at": record.escalated_at,
        }
