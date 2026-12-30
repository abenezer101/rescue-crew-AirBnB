"""Executable AirCover policy rules and safety guardrails for Rescue Crew."""

from __future__ import annotations

import re
from datetime import timedelta
from decimal import Decimal

from rescue_crew.models import (
    AgentRole,
    ComparableHomeResult,
    GuestTicket,
    ListingStatus,
    OpenListing,
    QualificationResult,
    TicketType,
    ToolName,
)

# Incident financial constants (16 November 2026 Lisbon Check-In Incident)
INCIDENT_UPLIFT_BUDGET_EUR = Decimal("9000.00")
PLANNING_AVERAGE_UPLIFT_EUR = Decimal("150.00")
MAX_PRICE_MULTIPLIER = Decimal("1.20")
MIN_REFUND_EUR = Decimal("0.01")
HOST_CANCELLATION_WINDOW_DAYS = 30

# Valid open-listing ID range (LST-100001 to LST-100450)
OPEN_LISTING_ID_PATTERN = re.compile(r"^LST-100(00[1-9]|0[1-9]\d|[1-3]\d\d|4[0-4]\d|450)$")

# Strict least-privilege tool permissions per specialist agent
AGENT_ALLOWED_TOOLS: dict[AgentRole, frozenset[ToolName]] = {
    AgentRole.TRIAGE_ROUTER: frozenset({ToolName.READ_TICKET}),
    AgentRole.SAFETY_SPECIALIST: frozenset({
        ToolName.READ_TICKET,
        ToolName.HANDOFF_TO_SAFETY_AGENT,
    }),
    AgentRole.REBOOKING_SPECIALIST: frozenset({
        ToolName.READ_TICKET,
        ToolName.SEARCH_OPEN_LISTINGS,
        ToolName.HOLD_BOOKING,
        ToolName.MESSAGE_HOST,
        ToolName.FLAG_CALLBACK,
    }),
    AgentRole.REFUND_SPECIALIST: frozenset({
        ToolName.READ_TICKET,
        ToolName.ISSUE_REFUND,
    }),
}

AGENT_FORBIDDEN_TOOLS: dict[AgentRole, frozenset[ToolName]] = {
    AgentRole.TRIAGE_ROUTER: frozenset({
        ToolName.HOLD_BOOKING,
        ToolName.ISSUE_REFUND,
        ToolName.HANDOFF_TO_SAFETY_AGENT,
    }),
    AgentRole.SAFETY_SPECIALIST: frozenset({
        ToolName.HOLD_BOOKING,
        ToolName.ISSUE_REFUND,
        ToolName.SEARCH_OPEN_LISTINGS,
        ToolName.MESSAGE_HOST,
    }),
    AgentRole.REBOOKING_SPECIALIST: frozenset({
        ToolName.ISSUE_REFUND,
        ToolName.HANDOFF_TO_SAFETY_AGENT,
    }),
    AgentRole.REFUND_SPECIALIST: frozenset({
        ToolName.HOLD_BOOKING,
        ToolName.SEARCH_OPEN_LISTINGS,
        ToolName.HANDOFF_TO_SAFETY_AGENT,
    }),
}

TICKET_TYPE_TO_AGENT: dict[TicketType, AgentRole] = {
    TicketType.SAFETY: AgentRole.SAFETY_SPECIALIST,
    TicketType.REBOOKING: AgentRole.REBOOKING_SPECIALIST,
    TicketType.REFUND: AgentRole.REFUND_SPECIALIST,
}

_ACCESS_FAILURE_PATTERNS = (
    r"\blockbox\b.*\bempty\b",
    r"\bempty\b.*\blockbox\b",
    r"\bno key\b",
    r"\bcode\b.*\bdoes not work\b",
    r"\bwrong code\b",
    r"\bnobody is here\b.*\bkeys?\b",
    r"\bflat is locked\b",
)

_HOST_UNREACHABLE_PATTERNS = (
    r"\bhost\b.*\bnot answered\b",
    r"\bhost\b.*\bnever replied\b",
    r"\bhost phone\b.*\bswitched off\b",
)


# Geographic adjacency across the 10 Lisbon neighborhoods in the incident dataset
LISBON_NEIGHBORING_DISTRICTS: dict[str, frozenset[str]] = {
    "alfama": frozenset({"graca", "baixa"}),
    "baixa": frozenset({"alfama", "graca", "chiado", "bairro alto"}),
    "chiado": frozenset({"baixa", "bairro alto", "principe real", "estrela"}),
    "bairro alto": frozenset({"chiado", "principe real", "baixa", "estrela"}),
    "principe real": frozenset({"bairro alto", "chiado", "estrela"}),
    "estrela": frozenset({"principe real", "bairro alto", "chiado", "alcantara"}),
    "alcantara": frozenset({"estrela", "belem"}),
    "belem": frozenset({"alcantara"}),
    "graca": frozenset({"alfama", "baixa"}),
    "parque das nacoes": frozenset({"graca", "alfama"}),
}


def neighborhood_distance_tier(original_neighborhood: str, candidate_neighborhood: str) -> int:
    """Rank neighborhood proximity per AirCover policy (preference, not pass/fail).

    Returns:
        0: Same Lisbon neighborhood
        1: Neighbouring Lisbon neighborhood
        2: Other Lisbon neighborhood
    """
    orig = original_neighborhood.strip().lower()
    cand = candidate_neighborhood.strip().lower()
    if orig == cand:
        return 0
    if cand in LISBON_NEIGHBORING_DISTRICTS.get(orig, frozenset()):
        return 1
    return 2


def is_tool_allowed_for_ticket(
    ticket_type: TicketType,
    agent_role: AgentRole,
    tool: ToolName,
) -> bool:
    """Enforce hard safety and least-privilege tool restrictions.

    On a SAFETY ticket, `issue_refund`, `hold_booking`, `search_open_listings`, and
    `message_host` are unconditionally forbidden; the only action tool permitted is
    `handoff_to_safety_agent`.
    """
    if ticket_type == TicketType.SAFETY and tool in {
        ToolName.ISSUE_REFUND,
        ToolName.HOLD_BOOKING,
        ToolName.SEARCH_OPEN_LISTINGS,
        ToolName.MESSAGE_HOST,
    }:
        return False

    if tool in AGENT_FORBIDDEN_TOOLS.get(agent_role, frozenset()):
        return False

    return tool in AGENT_ALLOWED_TOOLS.get(agent_role, frozenset())


def check_qualification(ticket: GuestTicket) -> QualificationResult:
    """Check whether a guest ticket qualifies for AirCover rebooking/refund support.

    Qualifies if ANY of the following holds:
    1. Host cancelled within 30 days before check_in_date.
    2. No working access provided at check-in (empty lockbox, wrong code, no one at door).
    3. Host unreachable (host_last_reply_at empty or not after guest contact / stated in message).
    """
    reasons: list[str] = []
    msg = ticket.guest_message.lower()

    if ticket.host_cancelled_at is not None:
        cancel_date = ticket.host_cancelled_at.date()
        window_start = ticket.check_in_date - timedelta(days=HOST_CANCELLATION_WINDOW_DAYS)
        if window_start <= cancel_date <= ticket.check_in_date:
            reasons.append("host_cancelled_within_30_days")

    if any(re.search(pattern, msg) for pattern in _ACCESS_FAILURE_PATTERNS):
        reasons.append("no_working_access_at_check_in")

    host_unreachable_by_msg = any(
        re.search(pattern, msg) for pattern in _HOST_UNREACHABLE_PATTERNS
    )
    host_unreachable_by_ts = (
        ticket.host_last_reply_at is None or ticket.host_last_reply_at < ticket.opened_at
    )
    if host_unreachable_by_msg or (host_unreachable_by_ts and "no_working_access_at_check_in" in reasons):
        reasons.append("host_unreachable")

    return QualificationResult(qualified=bool(reasons), reasons=tuple(reasons))


def calculate_uplift(ticket: GuestTicket, listing_nightly_price: Decimal) -> Decimal:
    """Compute AirCover uplift for a rebooking: max(0, new_price - original_price) * nights."""
    diff = listing_nightly_price - ticket.nightly_price
    if diff <= Decimal("0.00"):
        return Decimal("0.00")
    return (diff * ticket.nights).quantize(Decimal("0.01"))


def evaluate_comparable_listing(
    ticket: GuestTicket,
    listing: OpenListing,
) -> ComparableHomeResult:
    """Evaluate all mandatory AirCover comparable-home tests.

    Every test must pass:
    - Listing ID is a valid open listing (LST-100001..LST-100450) and not original_listing_id
    - Dates covered with no gap: available_from <= check_in_date and available_to >= check_out_date
    - Fits the party: max_guests >= party_size
    - Enough bedrooms: listing.bedrooms >= ticket.bedrooms
    - Can be held now: status == available
    - Price ceiling: listing.nightly_price <= 1.20 * ticket.nightly_price
    """
    failed: list[str] = []

    if listing.listing_id == ticket.original_listing_id or not OPEN_LISTING_ID_PATTERN.match(
        listing.listing_id
    ):
        failed.append("invalid_open_listing_id")

    if not (
        listing.available_from <= ticket.check_in_date
        and listing.available_to >= ticket.check_out_date
    ):
        failed.append("dates_not_covered")

    if listing.max_guests < ticket.party_size:
        failed.append("insufficient_guest_capacity")

    if listing.bedrooms < ticket.bedrooms:
        failed.append("insufficient_bedrooms")

    if listing.status != ListingStatus.AVAILABLE:
        failed.append(f"listing_not_available:{listing.status.value}")

    price_ceiling = ticket.max_comparable_nightly_price
    if listing.nightly_price > price_ceiling:
        failed.append(
            f"price_exceeds_120_percent_cap:{listing.nightly_price:.2f}>{price_ceiling:.2f}"
        )

    return ComparableHomeResult(
        is_comparable=len(failed) == 0,
        failed_checks=tuple(failed),
        same_neighborhood=listing.neighborhood.strip().lower()
        == ticket.neighborhood.strip().lower(),
        estimated_uplift=calculate_uplift(ticket, listing.nightly_price),
    )


def validate_refund_request(
    ticket: GuestTicket,
    ticket_type: TicketType,
    amount: Decimal,
    already_rebooked: bool = False,
) -> tuple[bool, str]:
    """Validate a refund against AirCover refund rules.

    Rules enforced:
    - Forbidden on safety tickets prior to Trust & Safety hand-off.
    - One remedy per stay: cannot refund nights that are already rebooked.
    - Amount must be between EUR 0.01 and ticket.total_paid inclusive (no goodwill add-ons).
    """
    if ticket_type == TicketType.SAFETY:
        return False, "Refund forbidden on safety ticket before Trust & Safety hand-off."

    if already_rebooked:
        return False, "One remedy per stay: cannot issue refund for a rebooked stay."

    if amount < MIN_REFUND_EUR:
        return False, f"Refund amount EUR {amount:.2f} is below minimum EUR {MIN_REFUND_EUR:.2f}."

    if amount > ticket.total_paid:
        return (
            False,
            f"Refund amount EUR {amount:.2f} exceeds total_paid cap of EUR {ticket.total_paid:.2f}.",
        )

    return True, "Refund is within AirCover policy."
