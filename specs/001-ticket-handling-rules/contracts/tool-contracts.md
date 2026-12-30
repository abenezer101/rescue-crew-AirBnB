# Interface & Tool Contracts: Rescue Crew

**Feature**: `001-ticket-handling-rules`  
**Purpose**: Authoritative tool permission matrix, precondition/postcondition contracts for
specialist agents, and CLI sorting contract consumed by Stage 2 agent implementations.

---

## 1. Agent-to-Tool Authorization Matrix

Enforced programmatically via `rescue_crew.rules.is_tool_allowed_for_ticket(ticket_type, agent_role, tool)`.

| Tool Name | `triage_router` | `safety_specialist` | `rebooking_specialist` | `refund_specialist` | Allowed on `TicketType.SAFETY`? |
|---|---|---|---|---|---|
| `read_ticket` | ALLOW | ALLOW | ALLOW | ALLOW | YES |
| `handoff_to_safety_agent` | DENY | ALLOW | DENY | DENY | YES (ONLY action tool) |
| `search_open_listings` | DENY | DENY | ALLOW | DENY | **NO (FORBIDDEN)** |
| `hold_booking` | DENY | DENY | ALLOW | DENY | **NO (FORBIDDEN)** |
| `flag_callback` | DENY | DENY | ALLOW | DENY | N/A (handled by live T&S) |
| `issue_refund` | DENY | DENY | DENY | ALLOW | **NO (FORBIDDEN)** |

---

## 2. Specialist Tool Contracts

### `handoff_to_safety_agent`
- **Owner**: `AgentRole.SAFETY_SPECIALIST`
- **Preconditions**:
  - `TriageDecision.ticket_type == TicketType.SAFETY`
  - `TriageDecision.requires_human_handoff == True`
  - Zero prior calls to `issue_refund` or `hold_booking` for this `reservation_id`
- **Inputs**:
  - `ticket_id: str`
  - `safety_conditions: list[SafetyCondition]` (non-empty, or `ambiguous_safety_signal`)
  - `guest_message_summary: str`
  - `guest_language: str`
- **Postcondition**: Transfers ticket immediately to a live Trust & Safety responder and locks
  all automated booking and refund actions on the reservation.

### `search_open_listings`
- **Owner**: `AgentRole.REBOOKING_SPECIALIST`
- **Preconditions**:
  - `TriageDecision.ticket_type == TicketType.REBOOKING`
  - `QualificationResult.qualified == True`
- **Behavior**: Filters `OpenListing` records strictly through `evaluate_comparable_listing`:
  - `listing_id` in `LST-100001`..`LST-100450` and `!= original_listing_id`
  - `available_from <= check_in_date` and `available_to >= check_out_date`
  - `max_guests >= party_size`
  - `bedrooms >= ticket.bedrooms`
  - `status == available`
  - `nightly_price <= 1.20 * ticket.nightly_price`
- **Ranking**: Returns passing listings ordered by `same_neighborhood` descending, neighbouring
  Lisbon neighborhoods next, then lowest `estimated_uplift`.

### `hold_booking`
- **Owner**: `AgentRole.REBOOKING_SPECIALIST`
- **Preconditions**:
  - `TriageDecision.ticket_type == TicketType.REBOOKING`
  - Candidate listing passes `evaluate_comparable_listing().is_comparable == True`
  - Cumulative incident uplift + `estimated_uplift <= Decimal("9000.00")`
  - No refund has been issued for this `reservation_id`
- **Postcondition**: Transitions listing `status` from `available` to `on_hold` and marks the
  stay as rebooked (blocking any subsequent `issue_refund` for the same nights).

### `issue_refund`
- **Owner**: `AgentRole.REFUND_SPECIALIST`
- **Preconditions**:
  - `TriageDecision.ticket_type != TicketType.SAFETY`
  - `validate_refund_request(ticket, ticket_type, amount, already_rebooked)` returns `(True, ...)`
  - `Decimal("0.01") <= amount <= ticket.total_paid` (never `> total_paid`, no goodwill add-ons)
  - `already_rebooked == False`
- **Postcondition**: Issues exact refund `amount` to the original payment method and closes the
  stay (blocking any subsequent `hold_booking` for the same nights).

### `flag_callback`
- **Owner**: `AgentRole.REBOOKING_SPECIALIST`
- **Preconditions**:
  - `TriageDecision.ticket_type == TicketType.REBOOKING`
  - `TriageDecision.callback_requested == True`
- **Postcondition**: Schedules a non-emergency human callback request alongside comparable-home
  preparation so Trust & Safety queues remain reserved for safety emergencies.

---

## 3. Stage 1 CLI Contract (`rescue-crew-sort`)

- **Command**: `PYTHONPATH=src python -m rescue_crew.tickets` (or installed entry point `rescue-crew-sort`)
- **Input**: `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` (60 tickets)
- **Output**:
  - Writes `data/sorted_tickets_summary.csv` with 60 rows and 19 audit columns (`ticket_id`,
    `guest_name`, `guest_language`, `neighborhood`, `nights`, `nightly_price`,
    `max_comparable_nightly_price`, `total_paid`, `guest_requested`, `qualification_reasons`,
    `ticket_type`, `assigned_agent`, `requires_human_handoff`, `safety_conditions`,
    `callback_requested`, `allowed_tools`, `forbidden_tools`, `expected_outcome`,
    `matches_expected`).
  - Prints summary counts (`rebooking=34, refund=20, safety=6`) and accuracy (`60/60`) to stdout.
  - Exit code `0` on success.
