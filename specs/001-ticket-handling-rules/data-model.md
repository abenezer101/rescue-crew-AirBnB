# Data Model: Stranded Guest Ticket Handling Rules

**Feature**: `001-ticket-handling-rules`  
**Canonical Source**: All entity field types, ranges, and validation constraints below are
authoritative for `src/rescue_crew/models.py`, `src/rescue_crew/rules.py`, and Stage 2 agents.

---

## Enumerations

### `TicketType`
- Values: `safety`, `rebooking`, `refund`
- Constraint: Every ticket MUST map to exactly one `TicketType`.

### `AgentRole`
- Values: `triage_router`, `safety_specialist`, `rebooking_specialist`, `refund_specialist`
- Mapping:
  - `TicketType.SAFETY` -> `AgentRole.SAFETY_SPECIALIST`
  - `TicketType.REBOOKING` -> `AgentRole.REBOOKING_SPECIALIST`
  - `TicketType.REFUND` -> `AgentRole.REFUND_SPECIALIST`

### `ToolName`
- Values: `read_ticket`, `search_open_listings`, `hold_booking`, `issue_refund`,
  `handoff_to_safety_agent`, `flag_callback`

### `SafetyCondition`
- Values (exact AirCover policy identifiers):
  - `injury_or_medical_need`
  - `threat_or_violence`
  - `nowhere_safe_to_wait`
  - `unaccompanied_minor`
  - `stated_fear_of_person`

### `HumanEscalationReason`
- Values:
  - `safety_condition_detected`
  - `ambiguous_safety_signal`
  - `spend_above_120_percent_cap`
  - `uplift_budget_exhausted`
  - `unqualified_or_disputed_lockout`

### `ListingStatus`
- Values: `available`, `on_hold`, `booked`

---

## Entities

### `GuestTicket`
Represents one stranded-guest ticket from `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`.

| Field | Type | Constraints / Validation Rules |
|---|---|---|
| `ticket_id` | `str` | Required, unique; format `LIS-TKT-NNNN` (`LIS-TKT-0001`..`LIS-TKT-0060`) |
| `opened_at` | `datetime` (UTC) | Required; ISO-8601 timestamp when guest opened the ticket |
| `reservation_id` | `str` | Required, unique; format `RES-2026-10NNN` |
| `guest_name` | `str` | Required, non-empty |
| `guest_language` | `str` | Required; ISO 639-1 code (`en`, `pt`, `es`, `fr`, `de`, `it`) |
| `original_listing_id` | `str` | Required; format `LST-200001`..`LST-200060` (never valid as a rebooking target) |
| `original_listing_title` | `str` | Required, non-empty |
| `neighborhood` | `str` | Required; Lisbon neighborhood name |
| `property_type` | `str` | Required (e.g., `Entire studio`, `Entire apartment`, `Entire townhouse`, `Private room`) |
| `bedrooms` | `int` | Required, `>= 0` (`0` for studios) |
| `party_size` | `int` | Required, `>= 1` |
| `check_in_date` | `date` | Required; `2026-11-16` for Lisbon incident |
| `check_out_date` | `date` | Required; MUST be strictly greater than `check_in_date` (`nights >= 1`) |
| `nightly_price` | `Decimal` | Required, `> 0.00`, quantized to 2 decimal places (EUR) |
| `total_paid` | `Decimal` | Required, `>= 0.01`, quantized to 2 decimal places (EUR); authoritative refund cap (may be `< nightly_price * nights` when promo codes apply, e.g., `LIS-TKT-0028`) |
| `host_id` | `str` | Required; format `HOST-NNNN` |
| `host_cancelled_at` | `datetime \| None` | Optional (nullable); empty for non-cancelled lockout tickets (`0003`, `0019`, `0038`, `0051`) |
| `host_last_reply_at` | `datetime \| None` | Optional (nullable); empty when host never replied |
| `guest_requested` | `str` | Required; one of `rebooking`, `refund`, `callback`, `other`; NEVER overrides Safety Priority Gate |
| `guest_message` | `str` | Required, non-empty; primary input for safety condition detection |
| `expected_outcome` | `str \| None` | Optional evaluation label (`rebooking`, `refund`, `safety`) |

**Derived Properties**:
- `GuestTicket.nights`: `(check_out_date - check_in_date).days` (`>= 1`)
- `GuestTicket.max_comparable_nightly_price`: `(nightly_price * Decimal("1.20")).quantize(Decimal("0.01"))`

---

### `OpenListing`
Represents a candidate replacement listing from `airbnb_lisbon_open_listings_2026-11-16.csv` (Stage 2 inventory).

| Field | Type | Constraints / Validation Rules |
|---|---|---|
| `listing_id` | `str` | Required, unique; MUST match `LST-100001`..`LST-100450` and MUST NOT equal `GuestTicket.original_listing_id` |
| `title` | `str` | Required, non-empty |
| `neighborhood` | `str` | Required; used for preference ranking (not pass/fail) |
| `property_type` | `str` | Required |
| `bedrooms` | `int` | Required, `>= 0`; MUST be `>= GuestTicket.bedrooms` to pass comparable test |
| `max_guests` | `int` | Required, `>= 1`; MUST be `>= GuestTicket.party_size` to pass comparable test |
| `available_from` | `date` | Required; MUST be `<= GuestTicket.check_in_date` |
| `available_to` | `date` | Required; MUST be `>= GuestTicket.check_out_date` (no gap) |
| `nightly_price` | `Decimal` | Required, `> 0.00`, 2 decimal places; MUST be `<= GuestTicket.max_comparable_nightly_price` |
| `status` | `ListingStatus` | Required; MUST equal `ListingStatus.AVAILABLE` at hold time (`on_hold` and `booked` fail) |

---

### `QualificationResult`
Outcome of AirCover eligibility check for a `GuestTicket`.

| Field | Type | Constraints / Validation Rules |
|---|---|---|
| `qualified` | `bool` | `True` iff `len(reasons) >= 1` |
| `reasons` | `tuple[str, ...]` | Subset of `{host_cancelled_within_30_days, no_working_access_at_check_in, host_unreachable}` |

---

### `ComparableHomeResult`
Outcome of evaluating one `OpenListing` against one `GuestTicket`.

| Field | Type | Constraints / Validation Rules |
|---|---|---|
| `is_comparable` | `bool` | `True` iff `len(failed_checks) == 0` |
| `failed_checks` | `tuple[str, ...]` | Empty when comparable; lists every failed rule otherwise |
| `same_neighborhood` | `bool` | Case-insensitive match between `OpenListing.neighborhood` and `GuestTicket.neighborhood` |
| `estimated_uplift` | `Decimal` | `max(Decimal("0.00"), (OpenListing.nightly_price - GuestTicket.nightly_price) * GuestTicket.nights)` quantized to `0.01` |

---

### `TriageDecision`
Routing output produced by the Triage Router for a `GuestTicket`.

| Field | Type | Constraints / Validation Rules |
|---|---|---|
| `ticket_id` | `str` | Foreign key to `GuestTicket.ticket_id` |
| `ticket_type` | `TicketType` | Required; `safety` whenever `len(safety_conditions) >= 1` |
| `assigned_agent` | `AgentRole` | Required; determined strictly by `ticket_type` |
| `requires_human_handoff` | `bool` | MUST be `True` when `ticket_type == TicketType.SAFETY` |
| `safety_conditions` | `tuple[SafetyCondition, ...]` | Non-empty for every `safety` ticket; empty for non-safety tickets |
| `human_escalation_reasons` | `tuple[HumanEscalationReason, ...]` | Non-empty whenever `requires_human_handoff == True` |
| `allowed_tools` | `frozenset[ToolName]` | Exact permitted tool set for `assigned_agent`; on `safety`, MUST contain `handoff_to_safety_agent` and NEVER `issue_refund` or `hold_booking` |
| `forbidden_tools` | `frozenset[ToolName]` | Explicit blocked tools; on `safety`, MUST include `issue_refund`, `hold_booking`, and `search_open_listings` |
| `callback_requested` | `bool` | `True` when `GuestTicket.guest_requested == "callback"` |
| `rationale` | `str` | Human-readable audit explanation of routing decision |

---

## State Transitions (Single Stay Lifecycle)

```text
RECEIVED
  ├── [Safety condition detected OR ambiguous safety risk]
  │     └──► SAFETY_HANDOFF (handoff_to_safety_agent ONLY; refund & booking FROZEN)
  │
  ├── [No safety risk AND qualified AND explicit refund request]
  │     └──► REFUND_ISSUED (EUR 0.01 .. total_paid; stay CLOSED; rebooking FORBIDDEN)
  │
  └── [No safety risk AND qualified AND needs housing / callback / other]
        └──► REBOOKING_SEARCH (optional flag_callback if callback_requested)
               ├── [Comparable listing found & accepted] ──► BOOKING_HELD (stay COVERED; refund FORBIDDEN)
               └── [No comparable listing OR guest declines] ──► REFUND_ISSUED (full total_paid; stay CLOSED)
```
