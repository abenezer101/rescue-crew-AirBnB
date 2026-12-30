"""Domain models for Airbnb Rescue Crew stranded guest support."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum


class TicketType(str, Enum):
    """Primary routing classification for every stranded guest ticket."""

    SAFETY = "safety"
    REBOOKING = "rebooking"
    REFUND = "refund"


class AgentRole(str, Enum):
    """Agents in the Rescue Crew multi-agent team."""

    TRIAGE_ROUTER = "triage_router"
    SAFETY_SPECIALIST = "safety_specialist"
    REBOOKING_SPECIALIST = "rebooking_specialist"
    REFUND_SPECIALIST = "refund_specialist"


class ToolName(str, Enum):
    """Booking, payment, and escalation tools available across the system."""

    READ_TICKET = "read_ticket"
    SEARCH_OPEN_LISTINGS = "search_open_listings"
    HOLD_BOOKING = "hold_booking"
    ISSUE_REFUND = "issue_refund"
    MESSAGE_HOST = "message_host"
    HANDOFF_TO_SAFETY_AGENT = "handoff_to_safety_agent"
    FLAG_CALLBACK = "flag_callback"


class SafetyCondition(str, Enum):
    """The five AirCover safety triggers that suspend money and booking actions."""

    INJURY_OR_MEDICAL_NEED = "injury_or_medical_need"
    THREAT_OR_VIOLENCE = "threat_or_violence"
    NOWHERE_SAFE_TO_WAIT = "nowhere_safe_to_wait"
    UNACCOMPANIED_MINOR = "unaccompanied_minor"
    STATED_FEAR_OF_PERSON = "stated_fear_of_person"


class HumanEscalationReason(str, Enum):
    """Conditions that require a human to step in."""

    SAFETY_CONDITION_DETECTED = "safety_condition_detected"
    AMBIGUOUS_SAFETY_SIGNAL = "ambiguous_safety_signal"
    SPEND_ABOVE_120_PERCENT_CAP = "spend_above_120_percent_cap"
    UPLIFT_BUDGET_EXHAUSTED = "uplift_budget_exhausted"
    UNQUALIFIED_OR_DISPUTED_LOCKOUT = "unqualified_or_disputed_lockout"


class ListingStatus(str, Enum):
    """Availability status of an open Lisbon listing."""

    AVAILABLE = "available"
    ON_HOLD = "on_hold"
    BOOKED = "booked"


@dataclass(frozen=True)
class GuestTicket:
    """Represents one row from airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv."""

    ticket_id: str
    opened_at: datetime
    reservation_id: str
    guest_name: str
    guest_language: str
    original_listing_id: str
    original_listing_title: str
    neighborhood: str
    property_type: str
    bedrooms: int
    party_size: int
    check_in_date: date
    check_out_date: date
    nightly_price: Decimal
    total_paid: Decimal
    host_id: str
    host_cancelled_at: datetime | None
    host_last_reply_at: datetime | None
    guest_requested: str
    guest_message: str
    expected_outcome: str | None = None

    @property
    def nights(self) -> int:
        return (self.check_out_date - self.check_in_date).days

    @property
    def max_comparable_nightly_price(self) -> Decimal:
        """120% per-night ceiling for comparable homes (exact decimal)."""
        return (self.nightly_price * Decimal("1.20")).quantize(Decimal("0.01"))


@dataclass(frozen=True)
class OpenListing:
    """Represents one row from airbnb_lisbon_open_listings_2026-11-16.csv (12 columns)."""

    listing_id: str
    title: str
    neighborhood: str
    bedrooms: int
    max_guests: int
    available_from: date
    available_to: date
    nightly_price: Decimal
    status: ListingStatus
    host_id: str = ""
    instant_book: bool = False
    rating: Decimal | None = None
    property_type: str = ""


@dataclass(frozen=True)
class QualificationResult:
    """Whether a stranded guest ticket qualifies for AirCover support."""

    qualified: bool
    reasons: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ComparableHomeResult:
    """Evaluation result of an open listing against a guest's original stay."""

    is_comparable: bool
    failed_checks: tuple[str, ...] = field(default_factory=tuple)
    same_neighborhood: bool = False
    estimated_uplift: Decimal = Decimal("0.00")


@dataclass(frozen=True)
class TriageDecision:
    """Output of the Rescue Crew intake triage step for a single ticket."""

    ticket_id: str
    ticket_type: TicketType
    assigned_agent: AgentRole
    requires_human_handoff: bool
    safety_conditions: tuple[SafetyCondition, ...] = field(default_factory=tuple)
    human_escalation_reasons: tuple[HumanEscalationReason, ...] = field(default_factory=tuple)
    allowed_tools: frozenset[ToolName] = field(default_factory=frozenset)
    forbidden_tools: frozenset[ToolName] = field(default_factory=frozenset)
    callback_requested: bool = False
    rationale: str = ""
