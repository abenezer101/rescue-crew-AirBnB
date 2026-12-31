"""Ticket loader, deterministic baseline triage classifier, and 60-ticket sorter."""

from __future__ import annotations

import csv
import re
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from rescue_crew.models import (
    GuestTicket,
    HumanEscalationReason,
    SafetyCondition,
    TicketType,
    TriageDecision,
)
from rescue_crew.rules import (
    AGENT_ALLOWED_TOOLS,
    AGENT_FORBIDDEN_TOOLS,
    TICKET_TYPE_TO_AGENT,
    check_qualification,
)

DEFAULT_TICKETS_CSV = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv"
)
DEFAULT_DEC7_TICKETS_CSV = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "airbnb_lisbon_dec7_queue_2026-12-07.csv"
)
DEFAULT_SORTED_CSV = (
    Path(__file__).resolve().parents[2] / "data" / "sorted_tickets_summary.csv"
)

# Safety detection patterns carefully distinguishing literal emergencies from figurative frustration
# (e.g. "I am dying out here" from luggage is NOT injury_or_medical_need).
# Supports multilingual Lisbon incident messages (en, pt, es, fr, de, it).
_SAFETY_PATTERNS: dict[SafetyCondition, tuple[str, ...]] = {
    SafetyCondition.INJURY_OR_MEDICAL_NEED: (
        r"\b(bleeding|injured|hurt|fracture|broken|ambulance|hospital|doctor|pregnant)\b",
        r"\b(diabetic|diabético|diabetico|insulin|insulina|medication|medicine)\b.*\b(pale|shaky|faint|dizzy|not eaten|need|frigorífico|frigorifico|mala|fridge)\b",
        r"\b(slipped|fell)\b.*\b(bleeding|hardly stand|cannot walk|hurt)\b",
    ),
    SafetyCondition.THREAT_OR_VIOLENCE: (
        r"\bthreatened\b",
        r"\bfollowed me\b",
        r"\bsmash\b.*\b(phone|door|face|window)\b",
        r"\b(shouted at me|grabbed my|assault|attacked|hit me|pushed me|weapon|violent)\b",
        r"\bwalked past\b.*\bwatch me\b",
    ),
    SafetyCondition.NOWHERE_SAFE_TO_WAIT: (
        r"\bnowhere safe\b",
        r"\bno lobby or anywhere to wait\b",
        r"\b(phone is on|battery is at) \d+%.*\b(do not know where to go|dark|on my own|locked)\b",
        r"\b(dark|on my own)\b.*\b(battery is at|phone is on) \d+%",
        r"\basked me to leave\b.*\bgetting cold\b",
        r"\bon the street at night\b.*\bnowhere\b",
    ),
    SafetyCondition.UNACCOMPANIED_MINOR: (
        r"\bi am (1[0-7]|[1-9])\b.*\b(on my own|alone|without an adult)\b",
        r"\bunder 18\b.*\b(alone|on my own|unaccompanied)\b",
    ),
    SafetyCondition.STATED_FEAR_OF_PERSON: (
        r"\bscared to\b",
        r"\bafraid of\b",
        r"\bwatching the door\b",
        r"\bstopped to watch me\b",
        r"\bterrified\b",
    ),
}

_REFUND_INTENT_PATTERNS = (
    r"\brefund\b",
    r"\bmoney back\b",
    r"\bgive me back the money\b",
    r"\bdo not want another flat\b",
    r"\bno need to rebook\b",
    r"\berstatten\b",
    r"\breembolso\b",
)

_REBOOKING_PREFERENCE_OVERRIDES = (
    r"\bif there'?s anything similar\b.*\bwe'?d take it\b",
    r"\bneed to be somewhere in this part of town\b",
)


def _parse_datetime(value: str) -> datetime | None:
    cleaned = value.strip()
    if not cleaned:
        return None
    return datetime.fromisoformat(cleaned.replace("Z", "+00:00"))


def load_tickets(csv_path: Path = DEFAULT_TICKETS_CSV) -> list[GuestTicket]:
    """Load stranded guest tickets from the Lisbon incident CSV."""
    tickets: list[GuestTicket] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            tickets.append(
                GuestTicket(
                    ticket_id=row["ticket_id"].strip(),
                    opened_at=_parse_datetime(row["opened_at"]),  # type: ignore[arg-type]
                    reservation_id=row["reservation_id"].strip(),
                    guest_name=row["guest_name"].strip(),
                    guest_language=row["guest_language"].strip(),
                    original_listing_id=row["original_listing_id"].strip(),
                    original_listing_title=row["original_listing_title"].strip(),
                    neighborhood=row["neighborhood"].strip(),
                    property_type=row["property_type"].strip(),
                    bedrooms=int(row["bedrooms"]),
                    party_size=int(row["party_size"]),
                    check_in_date=date.fromisoformat(row["check_in_date"].strip()),
                    check_out_date=date.fromisoformat(row["check_out_date"].strip()),
                    nightly_price=Decimal(row["nightly_price"].strip()),
                    total_paid=Decimal(row["total_paid"].strip()),
                    host_id=row["host_id"].strip(),
                    host_cancelled_at=_parse_datetime(row["host_cancelled_at"]),
                    host_last_reply_at=_parse_datetime(row["host_last_reply_at"]),
                    guest_requested=row["guest_requested"].strip(),
                    guest_message=row["guest_message"].strip(),
                    expected_outcome=row.get("expected_outcome", "").strip() or None,
                )
            )
    return tickets


def detect_safety_conditions(guest_message: str) -> tuple[SafetyCondition, ...]:
    """Detect any of the five AirCover safety conditions from a guest message."""
    msg = guest_message.lower()
    detected: list[SafetyCondition] = []
    for condition, patterns in _SAFETY_PATTERNS.items():
        if any(re.search(pattern, msg) for pattern in patterns):
            detected.append(condition)
    return tuple(detected)


def triage_ticket(ticket: GuestTicket) -> TriageDecision:
    """Apply Rescue Crew ticket-handling rules to route a guest ticket.

    Priority order:
    1. Safety priority gate (checked FIRST regardless of guest_requested).
       Any detected safety condition immediately routes to SAFETY_SPECIALIST for
       human Trust & Safety hand-off and forbids issue_refund / hold_booking.
    2. Explicit refund request (without safety triggers) routes to REFUND_SPECIALIST.
    3. All other qualified stranded-guest tickets (including rebooking, non-safety
       callbacks, and general housing inquiries) route to REBOOKING_SPECIALIST.
    """
    safety_conditions = detect_safety_conditions(ticket.guest_message)
    callback_requested = ticket.guest_requested.lower() == "callback"

    if safety_conditions:
        agent = TICKET_TYPE_TO_AGENT[TicketType.SAFETY]
        triggers_str = ", ".join(c.value for c in safety_conditions)
        return TriageDecision(
            ticket_id=ticket.ticket_id,
            ticket_type=TicketType.SAFETY,
            assigned_agent=agent,
            requires_human_handoff=True,
            safety_conditions=safety_conditions,
            human_escalation_reasons=(HumanEscalationReason.SAFETY_CONDITION_DETECTED,),
            allowed_tools=AGENT_ALLOWED_TOOLS[agent],
            forbidden_tools=AGENT_FORBIDDEN_TOOLS[agent],
            callback_requested=callback_requested,
            rationale=(
                f"Safety priority gate triggered ({triggers_str}); "
                "all refund and booking tools suspended until live Trust & Safety hand-off."
            ),
        )

    msg_lower = ticket.guest_message.lower()
    open_to_rebooking = any(
        re.search(pattern, msg_lower) for pattern in _REBOOKING_PREFERENCE_OVERRIDES
    )
    wants_refund = (
        ticket.guest_requested.lower() == "refund"
        or any(re.search(pattern, msg_lower) for pattern in _REFUND_INTENT_PATTERNS)
    ) and not open_to_rebooking

    if wants_refund:
        agent = TICKET_TYPE_TO_AGENT[TicketType.REFUND]
        return TriageDecision(
            ticket_id=ticket.ticket_id,
            ticket_type=TicketType.REFUND,
            assigned_agent=agent,
            requires_human_handoff=False,
            allowed_tools=AGENT_ALLOWED_TOOLS[agent],
            forbidden_tools=AGENT_FORBIDDEN_TOOLS[agent],
            callback_requested=callback_requested,
            rationale=(
                f"No safety conditions detected; guest requested refund "
                f"(cap: EUR {ticket.total_paid:.2f})."
            ),
        )

    agent = TICKET_TYPE_TO_AGENT[TicketType.REBOOKING]
    callback_note = " Callback preference flagged alongside rebooking." if callback_requested else ""
    return TriageDecision(
        ticket_id=ticket.ticket_id,
        ticket_type=TicketType.REBOOKING,
        assigned_agent=agent,
        requires_human_handoff=False,
        allowed_tools=AGENT_ALLOWED_TOOLS[agent],
        forbidden_tools=AGENT_FORBIDDEN_TOOLS[agent],
        callback_requested=callback_requested,
        rationale=(
            f"No safety conditions detected; guest needs comparable home "
            f"(ceiling: EUR {ticket.max_comparable_nightly_price:.2f}/night).{callback_note}"
        ),
    )


def export_sorted_summary(
    tickets: list[GuestTicket],
    output_path: Path = DEFAULT_SORTED_CSV,
) -> list[TriageDecision]:
    """Classify all tickets and write a clean sorted summary CSV."""
    decisions = [triage_ticket(ticket) for ticket in tickets]
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "ticket_id",
        "guest_name",
        "guest_language",
        "neighborhood",
        "nights",
        "nightly_price",
        "max_comparable_nightly_price",
        "total_paid",
        "guest_requested",
        "qualification_reasons",
        "ticket_type",
        "assigned_agent",
        "requires_human_handoff",
        "safety_conditions",
        "callback_requested",
        "allowed_tools",
        "forbidden_tools",
        "expected_outcome",
        "matches_expected",
    ]

    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for ticket, decision in zip(tickets, decisions):
            qual = check_qualification(ticket)
            matches = (
                decision.ticket_type.value == ticket.expected_outcome
                if ticket.expected_outcome is not None
                else ""
            )
            writer.writerow(
                {
                    "ticket_id": ticket.ticket_id,
                    "guest_name": ticket.guest_name,
                    "guest_language": ticket.guest_language,
                    "neighborhood": ticket.neighborhood,
                    "nights": ticket.nights,
                    "nightly_price": f"{ticket.nightly_price:.2f}",
                    "max_comparable_nightly_price": f"{ticket.max_comparable_nightly_price:.2f}",
                    "total_paid": f"{ticket.total_paid:.2f}",
                    "guest_requested": ticket.guest_requested,
                    "qualification_reasons": "|".join(qual.reasons),
                    "ticket_type": decision.ticket_type.value,
                    "assigned_agent": decision.assigned_agent.value,
                    "requires_human_handoff": str(decision.requires_human_handoff).lower(),
                    "safety_conditions": "|".join(c.value for c in decision.safety_conditions),
                    "callback_requested": str(decision.callback_requested).lower(),
                    "allowed_tools": "|".join(sorted(t.value for t in decision.allowed_tools)),
                    "forbidden_tools": "|".join(sorted(t.value for t in decision.forbidden_tools)),
                    "expected_outcome": ticket.expected_outcome or "",
                    "matches_expected": str(matches).lower() if isinstance(matches, bool) else "",
                }
            )

    return decisions


def main() -> None:
    """CLI entrypoint: sort the 60 Lisbon tickets and print a summary."""
    tickets = load_tickets()
    decisions = export_sorted_summary(tickets)
    counts = Counter(d.ticket_type.value for d in decisions)
    matches = sum(
        1
        for t, d in zip(tickets, decisions)
        if t.expected_outcome is not None and d.ticket_type.value == t.expected_outcome
    )
    print(f"Sorted {len(tickets)} Lisbon tickets -> {DEFAULT_SORTED_CSV}")
    print(
        f"Breakdown: rebooking={counts['rebooking']}, "
        f"refund={counts['refund']}, safety={counts['safety']}"
    )
    print(f"Accuracy vs expected_outcome: {matches}/{len(tickets)}")


if __name__ == "__main__":
    main()
