# Feature Specification: FastMCP Booking Tools Server

**Feature Branch**: `002-fastmcp-booking-tools`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Build a FastMCP server exposing six booking tools that operate on the real 16 November 2026 Lisbon stranded guest tickets (60 rows) and Lisbon open listings export (450 rows, 12 columns): reservation lookup, open-home search, booking hold, refund issuance, host messaging, and safety hand-off. Every tool must be plainly described from the ticket handling rules and enforce AirCover policy guardrails so agents stay strictly within guest protection policy."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Reservation Lookup & Safety-First Hand-Off (Priority: P1)

A support agent receives a stranded guest ticket and looks up the reservation record to see the
guest's stay details, AirCover qualification status, safety risk flags, and exact price or
refund limits. Whenever a safety trigger is detected—even if the guest asked only for a
refund—the agent hands the guest immediately to a live Trust & Safety responder, locking the
reservation so no automated refund or booking hold can run.

**Why this priority**: Every downstream action depends on accurate reservation context and an
unbreakable safety lock so no guest in physical danger ever receives an automated refund or
booking hold instead of a live responder.

**Independent Test**: Look up both non-safety (`LIS-TKT-0002`, `LIS-TKT-0028`) and safety
(`LIS-TKT-0007`, `LIS-TKT-0034`) reservations, confirm safety status and policy bounds are
returned accurately, execute a safety hand-off on `LIS-TKT-0034`, and confirm all subsequent
automated refund and hold calls on that reservation are rejected.

**Acceptance Scenarios**:

1. **Given** a valid ticket or reservation identifier (`LIS-TKT-0002` or `RES-2026-10002`),
   **When** the reservation lookup tool is called, **Then** it returns the stay dates, party
   size, bedrooms, neighborhood, original nightly rate, 120% comparable-home ceiling, actual
   `total_paid` refund cap, AirCover qualification reasons, and safety triage result.
2. **Given** a safety ticket such as `LIS-TKT-0034` (guest followed from metro, asking for a
   refund), **When** the safety hand-off tool is called, **Then** the ticket is transferred to
   a live Trust & Safety agent with recorded safety conditions and the stay is locked against
   automated refunds and booking holds.
3. **Given** a safety ticket (`LIS-TKT-0007` or `LIS-TKT-0034`), **When** an agent attempts
   to call booking hold or refund issuance before human hand-off, **Then** the tool refuses the
   action and directs the agent to call the safety hand-off tool instead.

---

### User Story 2 - Comparable Open-Home Search and Booking Hold (Priority: P2)

A rebooking specialist searches the 450 real Lisbon open listings to find qualifying
replacement homes for an eligible stranded guest, preferring the same or a neighbouring Lisbon
neighborhood, and holds the chosen home so no other agent can double-book it while tracking
incident uplift within the EUR 9,000 budget.

**Why this priority**: 34 of the 60 Lisbon stranded guests need a comparable bed tonight before
midnight, and double-booking or exceeding the 120% nightly price ceiling breaks AirCover rules.

**Independent Test**: Search open homes for real rebooking tickets (`LIS-TKT-0001`,
`LIS-TKT-0002`, `LIS-TKT-0033`) against the 450-row Lisbon export, confirm every returned home
satisfies all 5 comparable-home rules (`status = available`, uninterrupted dates, guest
capacity, bedroom count, `<= 120%` nightly rate) and excludes `on_hold`/`booked` listings,
then hold a qualifying listing and verify it transitions to `on_hold` and cannot be double-held.

**Acceptance Scenarios**:

1. **Given** a qualified non-safety rebooking ticket (`LIS-TKT-0002`), **When** open-home
   search runs against the 450 Lisbon listings, **Then** only `available` listings (`LST-100001`
   to `LST-100450`) covering `2026-11-16` through `2026-11-21` with `max_guests >= 4`,
   `bedrooms >= 2`, and `nightly_price <= EUR 174.60` are returned, ranked with `Baixa` and
   neighbouring neighborhoods first.
2. **Given** a qualifying available listing for `LIS-TKT-0002`, **When** booking hold is
   called, **Then** the listing status becomes `on_hold`, uplift is added to the incident
   budget ledger, and a second hold on that same listing or a refund on the same stay is
   rejected.
3. **Given** a listing priced above 120% of the ticket's original nightly rate or currently
   `on_hold`/`booked`, **When** booking hold is called, **Then** the tool rejects the hold with
   the exact failed AirCover comparable-home checks.

---

### User Story 3 - Lawful Refund Issuance and Host Messaging (Priority: P3)

A refund specialist issues an accurate refund (strictly capped at `total_paid`, honoring promo
codes, and enforcing one remedy per stay) for a guest who declines rebooking or has no
comparable home available; meanwhile, support agents can message a host (for example, on
unreachable-host lockouts or replacement check-in coordination) with full audit logging and
safety guardrails.

**Why this priority**: 20 of the 60 guests choose a refund, and 4 lockout tickets require host
outreach while safety tickets involving a threatening host or relative must block routine host
messaging.

**Independent Test**: Issue a full refund on promo-discounted `LIS-TKT-0028` at `EUR 432.00`
(and confirm `EUR 432.01` and `EUR 480.00` are rejected), verify a refunded stay blocks
subsequent booking holds, message the unreachable host on lockout ticket `LIS-TKT-0003`, and
confirm host messaging is blocked on safety ticket `LIS-TKT-0046`.

**Acceptance Scenarios**:

1. **Given** promo-discounted refund ticket `LIS-TKT-0028` (`total_paid = EUR 432.00`,
   `4 × EUR 120.00 = EUR 480.00`), **When** refund issuance is called with `EUR 480.00` or
   `EUR 432.01`, **Then** the tool rejects it; **When** called with `EUR 432.00`, **Then** it
   records the refund and closes the stay against any future rebooking hold.
2. **Given** a non-safety lockout ticket (`LIS-TKT-0003`, empty lockbox, unreachable host),
   **When** host messaging is called, **Then** the message is logged with host ID, ticket ID,
   and timestamp.
3. **Given** safety ticket `LIS-TKT-0046` (host's brother threatened the guest on the stairs),
   **When** an agent attempts to message the host before Trust & Safety hand-off, **Then** the
   tool refuses the action and directs the agent to `handoff_to_safety_agent`.

---

### Edge Cases

- **Missing optional listing rating:** 23 of the 450 open Lisbon listings have blank `rating`
  values; open-home search must handle missing ratings cleanly without errors or dropping valid
  homes.
- **Original listing reuse:** Passing an original cancelled listing ID (`LST-200001`–`LST-200060`)
  to booking hold must always fail.
- **Double booking / concurrent hold attempts:** Holding a listing that was already placed
  `on_hold` by an earlier ticket must fail immediately.
- **Double remedy attempts:** Calling `issue_refund` on a held/rebooked stay or `hold_booking`
  on a refunded stay must fail under the one-remedy-per-stay rule.
- **Incident uplift budget exhaustion:** Any hold whose uplift would push cumulative incident
  uplift above `EUR 9,000.00` must be blocked.
- **Unknown ticket or listing ID:** Tools must return a clear structured error rather than
  crashing when given an invalid ID.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST expose exactly six booking tools through a FastMCP server:
  `lookup_reservation`, `search_open_homes`, `hold_booking`, `issue_refund`, `message_host`,
  and `handoff_to_safety_agent`.
- **FR-002**: Every tool MUST carry a clear, plain-language description derived directly from
  the Rescue Crew ticket handling rules and AirCover policy so agents know each tool's purpose,
  boundaries, and prohibited uses from tool metadata alone.
- **FR-003**: `lookup_reservation` MUST retrieve reservation details from the 60 real Lisbon
  stranded guest tickets (by ticket ID or reservation ID), including AirCover qualification
  status, safety-triage status, 120% nightly price ceiling, `total_paid` refund cap, and current
  remedy state.
- **FR-004**: `search_open_homes` MUST query the real 450-row Lisbon Open Listings Export
  (16 Nov 2026), return only listings passing every AirCover comparable-home rule (`available`
  status, uninterrupted date coverage, guest capacity, bedrooms, `<= 120%` nightly price, valid
  open listing ID), rank same and neighbouring Lisbon neighborhoods first, and refuse search on
  `safety` tickets.
- **FR-005**: `hold_booking` MUST validate all comparable-home rules, enforce safety isolation
  (forbidden on `safety` tickets), enforce one remedy per stay, check the EUR 9,000 cumulative
  uplift budget, transition the listing from `available` to `on_hold`, and record the hold.
- **FR-006**: `issue_refund` MUST enforce safety isolation (forbidden on `safety` tickets),
  enforce one remedy per stay, enforce exact bounds `[EUR 0.01, total_paid]` (no goodwill
  add-ons; honoring promo-code discounts), and close the stay.
- **FR-007**: `message_host` MUST record host outreach for valid original or replacement hosts
  while blocking automated host messaging on `safety` tickets prior to Trust & Safety hand-off.
- **FR-008**: `handoff_to_safety_agent` MUST escalate a ticket to a live Trust & Safety
  specialist with safety condition tags and lock the reservation against automated refunds or
  booking holds.
- **FR-009**: Project documentation (`README.md`) MUST include the key agent instruction
  excerpt, the printed list of all six registered FastMCP tools with their descriptions, and a
  comparison note checking at least one tool description against the ticket-handling rules and
  documenting what was verified or refined.

### Key Entities *(include if feature involves data)*

- **Open Listing Record**: One of the 450 Lisbon open listings containing listing ID, host ID,
  neighborhood, bedrooms, max guests, title, nightly price, availability start/end dates,
  current status (`available`, `on_hold`, `booked`), instant-book flag, and optional rating.
- **Booking Ledger State**: Stateful in-memory session store tracking held bookings, issued
  refunds, host messages, safety hand-offs, listing status transitions, and cumulative uplift
  spent against the EUR 9,000 incident budget.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All 450 open Lisbon listings (12 columns, `LST-100001`–`LST-100450`) and all 60
  Lisbon tickets load with zero parse errors (including all 23 listings with blank ratings).
- **SC-002**: The FastMCP server registers all 6 booking tools with plain, rule-grounded
  descriptions verifiable via a printable tool-list command.
- **SC-003**: 100% of homes returned by `search_open_homes` across real Lisbon rebooking
  tickets pass every AirCover comparable-home rule with 0 `on_hold`, `booked`, or over-120%
  listings leaked.
- **SC-004**: 0% safety leakage—calling `hold_booking`, `issue_refund`, `search_open_homes`, or
  `message_host` on any of the 6 Lisbon safety tickets is unconditionally rejected with a clear
  directive to call `handoff_to_safety_agent`.
- **SC-005**: 100% of financial and single-remedy invariants hold—promo-code over-refunds
  (`LIS-TKT-0028` above EUR 432.00), double holds on the same listing, refund-after-rebook, and
  rebook-after-refund are all rejected in automated tests.
- **SC-006**: `README.md` contains the key agent instruction excerpt, the exact printed 6-tool
  list, and the tool-description vs. ticket-rules audit note.

## Assumptions

- The FastMCP booking server stores mutable state (booking holds, refunds, host messages,
  safety hand-offs) in memory initialized from the two canonical CSV exports (`data/`), leaving
  the source CSV files immutable during runtime and tests.
- Lisbon neighborhood adjacency is modeled using a fixed geographic adjacency map of the 10
  Lisbon neighborhoods in the dataset so same-neighborhood matches rank first, neighbouring
  Lisbon neighborhoods rank second, and other Lisbon neighborhoods rank third.
- Stage 3 will connect live LLM agent teams (triage, safety, rebooking, refund) directly to
  this FastMCP server over stdio or in-process MCP client sessions.
