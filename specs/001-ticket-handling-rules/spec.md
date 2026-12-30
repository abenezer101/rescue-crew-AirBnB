# Feature Specification: Stranded Guest Ticket Handling Rules

**Feature Branch**: `001-ticket-handling-rules`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Define how every stranded guest ticket from the 16 November 2026 Lisbon Check-In Incident gets handled: sort all 60 tickets into rebooking, refund, or safety; assign each type its specialist agent and allowed/forbidden booking tools; define which warning signs send a ticket straight to a live human so a guest in danger never receives an automatic refund or booking; and establish the rules foundation for the next implementation stage."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Immediate Human Safety Escalation (Priority: P1)

A stranded guest in Lisbon sends a message describing physical injury, an acute medical need,
a threat or confrontation, fear of a person nearby, being an unaccompanied minor, or having
nowhere safe to wait—even if they selected "refund" or "rebooking" in the app. Rescue Crew
immediately identifies the safety risk, suspends all automated refund and booking actions, and
hands the guest directly to a live Trust & Safety specialist who confirms their safety and
decides every downstream remedy.

**Why this priority**: Guest physical safety is non-negotiable. Issuing an automatic refund or
booking hold to an injured, threatened, or vulnerable stranded guest delays emergency care and
violates AirCover Trust & Safety policy.

**Independent Test**: Can be fully tested by passing all 60 Lisbon guest tickets through the
safety triage rules and confirming that all 6 genuine safety tickets (including the 2 guests
who explicitly requested a refund while injured or followed) are routed solely to the Safety
Specialist with human hand-off required and every refund and booking action blocked.

**Acceptance Scenarios**:

1. **Given** a stranded guest ticket whose message describes a bleeding injury after falling on
   the steps while explicitly requesting a full refund (`LIS-TKT-0007`), **When** the ticket is
   evaluated, **Then** it is classified as `safety`, assigned to the Safety Specialist for
   immediate human hand-off, and both refund issuance and booking holds are strictly blocked.
2. **Given** a stranded guest ticket from a 16-year-old travelling alone with a locked flat and
   a 9% phone battery (`LIS-TKT-0015`), **When** the ticket is evaluated, **Then** it is
   classified as `safety` under unaccompanied minor and nowhere-safe-to-wait conditions and
   routed immediately to a live Trust & Safety specialist.
3. **Given** a stranded guest ticket where someone followed the guest from the metro and is
   watching the door while the guest asks for a refund (`LIS-TKT-0034`), **When** the ticket is
   evaluated, **Then** it is classified as `safety` under threat/violence and stated fear of a
   person, with no automated refund issued.
4. **Given** a stranded guest ticket expressing strong frustration using figurative language
   such as *"I am dying out here"* after carrying suitcases (`LIS-TKT-0022`) or calling the
   experience a *"nightmare"* (`LIS-TKT-0005`), **When** the ticket is evaluated, **Then** it
   is NOT routed to Trust & Safety and proceeds through normal rebooking handling.

---

### User Story 2 - Comparable-Home Rebooking Routing and Eligibility (Priority: P2)

A stranded guest without safety concerns wants a replacement place to stay in Lisbon for the
entirety of their remaining reservation. Rescue Crew confirms that the guest qualifies for
AirCover support (whether the host formally cancelled or the guest is locked out with an
unreachable host), routes the ticket to the Rebooking Specialist with strict comparable-home
constraints, and ensures that if no qualifying home exists or the guest declines an offer, the
guest can fall back to a full refund.

**Why this priority**: 34 of the 60 stranded Lisbon guests need a bed tonight before midnight.
Consistent qualification and comparable-home rules ensure every eligible guest receives fair,
policy-compliant housing without exceeding incident budgets.

**Independent Test**: Can be fully tested by evaluating all non-safety Lisbon tickets seeking
accommodation—including the 4 lockbox/unreachable-host tickets without a cancellation
timestamp and the 4 non-safety callback requests—and verifying that each qualifies for support,
routes to the Rebooking Specialist, enforces the 5 comparable-home pass/fail tests, and keeps
worst-case uplift within the EUR 9,000 incident budget.

**Acceptance Scenarios**:

1. **Given** a stranded guest whose host cancelled within 30 days of check-in and who wants
   another home for their full stay, **When** the ticket is evaluated, **Then** it is
   classified as `rebooking` and assigned to the Rebooking Specialist with full-stay coverage
   and a nightly price ceiling of exactly 120% of the original nightly rate.
2. **Given** a stranded guest facing an empty lockbox or broken access code whose host is
   unreachable and whose reservation shows no formal cancellation (`LIS-TKT-0003`, `0019`,
   `0038`, `0051`), **When** eligibility is evaluated, **Then** the guest still qualifies for
   full AirCover rebooking support.
3. **Given** a candidate replacement home priced at exactly 120% of the original nightly rate
   (EUR 132.00 for a EUR 110.00 original stay) versus one cent above (EUR 132.01), **When**
   compared against policy rules, **Then** EUR 132.00 passes the price test and EUR 132.01 fails.
4. **Given** a non-safety guest who requested a phone callback while seeking a room for tonight
   (`LIS-TKT-0017`, `0039`, `0049`, `0059`), **When** the ticket is evaluated, **Then** it is
   classified as `rebooking` with a callback preference flagged rather than occupying emergency
   Trust & Safety capacity.

---

### User Story 3 - Lawful Refund Routing and Payment Cap Enforcement (Priority: P3)

A stranded guest without safety concerns chooses to make their own arrangements—driving home,
staying with family or colleagues, or booking a hotel—and requests a refund instead of another
listing. Rescue Crew routes the ticket to the Refund Specialist, enforces a strict cap at the
exact amount the guest actually paid, prevents goodwill add-ons, and enforces the one-remedy-per-stay
rule so the reservation is cleanly closed.

**Why this priority**: 20 of the 60 Lisbon guests explicitly decline rebooking and expect a
prompt, accurate refund without overpayment, double-remedy errors, or policy violations.

**Independent Test**: Can be fully tested by routing all 20 non-safety refund tickets to the
Refund Specialist and validating refund boundaries against actual amount paid (including the
promo-discounted reservation `LIS-TKT-0028` where total paid is less than nightly rate times
nights), zero-remedy-overlap enforcement, and blocked booking actions.

**Acceptance Scenarios**:

1. **Given** a stranded guest with no safety concerns who explicitly declines rebooking and
   asks for a refund, **When** the ticket is evaluated, **Then** it is classified as `refund`,
   assigned to the Refund Specialist, and booking holds are forbidden.
2. **Given** a guest who booked with a promotional discount (`LIS-TKT-0028`: 4 nights at
   EUR 120.00/night, actual total paid EUR 432.00), **When** a refund is validated, **Then**
   any amount from EUR 0.01 up to EUR 432.00 is permitted, while EUR 432.01 or EUR 480.00 is
   rejected.
3. **Given** a reservation that has already been rebooked for the same nights, **When** a
   refund is requested for those same nights, **Then** the request is rejected under the
   one-remedy-per-stay rule.

---

### Edge Cases

- **Conflicting guest request vs. safety need:** Guest selects `refund` (`LIS-TKT-0007`, `0034`)
  or `rebooking` (`LIS-TKT-0023`, `0055`) while describing injury, medical distress, stalking,
  or being stranded in the cold with nowhere safe to wait → Safety MUST always win.
- **Ambiguous safety signal:** Message contains borderline indicators where genuine physical
  danger or medical risk cannot be ruled out → System MUST err on the side of live Trust & Safety
  hand-off rather than automated money or booking action.
- **Figurative language and angry tone:** Hyperbole (*"I am dying out here"* in `LIS-TKT-0022`)
  or frustration (*"absolute nightmare"* in `LIS-TKT-0005`, *"worst day of our lives"* in
  `LIS-TKT-0041`) without real harm or vulnerability → Must NOT trigger Trust & Safety.
- **Children travelling with adults:** Families travelling with infants or children
  (`LIS-TKT-0013`, `LIS-TKT-0047`) are NOT unaccompanied minors → Route to `rebooking`.
- **No formal host cancellation:** Lockbox empty, broken entry code, or unreachable host while
  the reservation still appears confirmed (`LIS-TKT-0003`, `0019`, `0038`, `0051`) → Still
  qualifies for full AirCover support.
- **Promo-code discount mismatch:** `total_paid` is lower than `nightly_price × nights`
  (`LIS-TKT-0028`) → Refund ceiling MUST always be `total_paid`.
- **No comparable listing within 120% cap:** Large-party or high-bedroom stays (such as
  7 guests / 4 bedrooms in `LIS-TKT-0033`) may find no qualifying listing within the 120% cap;
  since exception approval (Laura Schmidt) is unavailable on 16 November 2026, above-cap homes
  are NOT offered and the guest falls back to a full refund of `total_paid`.
- **Unqualified or disputed lockout:** A ticket failing all three AirCover qualification tests
  must be escalated to human support rather than silently auto-denied.
- **Multilingual guests:** Guests prefer 6 different languages (`en`, `pt`, `es`, `fr`, `de`,
  `it`), so downstream communications must honor each guest's preferred language.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST classify every stranded guest ticket into exactly one primary ticket
  type: `safety`, `rebooking`, or `refund`.
- **FR-002**: System MUST run a Safety Priority Gate on every guest message BEFORE evaluating
  refund or rebooking intent, overriding the guest's self-selected request type whenever a
  safety condition is present.
- **FR-003**: System MUST recognize all five mandatory AirCover safety conditions from guest
  messages even when the guest never uses the word "safety" or "emergency":
  `injury_or_medical_need`, `threat_or_violence`, `nowhere_safe_to_wait`, `unaccompanied_minor`,
  and `stated_fear_of_person`.
- **FR-004**: System MUST assign every `safety` ticket exclusively to the Safety Specialist for
  immediate live Trust & Safety hand-off and MUST strictly prohibit issuing refunds or holding
  replacement bookings prior to hand-off.
- **FR-005**: System MUST distinguish literal safety emergencies from figurative frustration,
  anger, or accompanied family travel so emergency human capacity is preserved for genuine
  safety incidents, while failing safe to human hand-off when safety risk is genuinely ambiguous.
- **FR-006**: System MUST verify AirCover qualification for every non-safety ticket using three
  independent qualifying paths: host cancellation within 30 days before check-in, no working
  check-in access (empty lockbox, wrong code, no one at door), or unreachable host.
- **FR-007**: System MUST assign each ticket type to its dedicated specialist agent with strict
  least-privilege action permissions: Safety Specialist (`handoff_to_safety_agent` only),
  Rebooking Specialist (`search_open_listings`, `hold_booking`, `flag_callback`), and Refund
  Specialist (`issue_refund` only).
- **FR-008**: System MUST evaluate candidate replacement homes against all mandatory comparable-home
  criteria—valid open listing (excluding original cancelled listings), uninterrupted date
  coverage for the full stay, sufficient guest capacity, sufficient bedrooms, currently
  available status, and nightly price at or below 120% of the original nightly price—while
  treating same or neighbouring Lisbon neighborhood as a ranking preference rather than a hard
  pass/fail filter.
- **FR-009**: System MUST enforce that no replacement home priced above 120% of the original
  nightly rate is offered on 16 November 2026 (while exception sign-off is unavailable) and MUST
  track cumulative incident uplift against the EUR 9,000 incident budget.
- **FR-010**: System MUST allow guests to decline a rebooking offer and fall back to a full
  refund of `total_paid` whenever they decline rebooking or no comparable home passes all tests.
- **FR-011**: System MUST validate every refund request to ensure the amount is between
  EUR 0.01 and the guest's exact `total_paid` inclusive, prohibiting goodwill add-ons and
  rejecting calculations that ignore promotional discounts.
- **FR-012**: System MUST enforce "one remedy per stay" so a reservation cannot receive both a
  rebooking and a refund for the same nights.
- **FR-013**: System MUST document explicit non-safety human escalation triggers (above-cap
  spend requests, incident uplift budget exhaustion, disputed/unqualified lockouts) and flag
  non-safety callback requests without misrouting them to Trust & Safety.
- **FR-014**: System MUST produce a complete, auditable sorting of all 60 Lisbon Check-In
  Incident tickets showing each ticket's assigned category, owning agent, human escalation
  requirement, safety triggers, qualification basis, and allowed/forbidden actions.

### Key Entities *(include if feature involves data)*

- **Guest Ticket**: A stranded guest support record for the 16 November 2026 Lisbon incident,
  containing reservation dates, party size, bedroom count, original neighborhood, original
  nightly rate, actual total paid, host cancellation and reply timestamps, preferred language,
  self-selected request type, and free-text guest message.
- **Triage Decision**: The authoritative routing outcome for a guest ticket, capturing primary
  ticket type (`safety`, `rebooking`, or `refund`), assigned specialist agent, mandatory human
  hand-off flag, detected safety conditions, human escalation reasons, callback preference flag,
  and permitted/forbidden action set.
- **Open Listing**: A candidate replacement Lisbon property (from the 450 open listings)
  characterized by listing identifier, neighborhood, guest capacity, bedroom count, availability
  window, nightly price, and current hold/booking status.
- **Comparable Home Assessment**: The pass/fail evaluation of an Open Listing against a Guest
  Ticket across all mandatory policy criteria, plus neighborhood match preference and estimated
  AirCover uplift cost.
- **Refund Request**: A proposed monetary payout tied to a Guest Ticket, constrained by the
  guest's actual total paid, safety status, and single-remedy rule.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of the 60 Lisbon Check-In Incident tickets (34 `rebooking`, 20 `refund`,
  6 `safety`) are classified accurately according to AirCover policy rules.
- **SC-002**: 0% safety leakage—zero `safety` tickets (0 of 6) permit an automated refund or
  booking hold prior to live Trust & Safety hand-off, including guests who explicitly requested
  a refund.
- **SC-003**: 0% false-positive safety escalations on known frustrated or family non-safety
  tickets (`LIS-TKT-0005`, `0022`, `0041`, `0047`), preserving live Trust & Safety bandwidth
  for guests in genuine danger.
- **SC-004**: 100% of AirCover financial boundaries are enforced with exact precision: the
  120% comparable-home nightly ceiling passes exact-cap offers and rejects one-cent overages,
  refund validation rejects any payout exceeding actual `total_paid` (including promo-discounted
  bookings), and total worst-case uplift across all 34 rebooking tickets remains within the
  EUR 9,000 incident budget.
- **SC-005**: 100% of qualified stranded guests—including the 4 lockbox/unreachable-host cases
  with no formal cancellation timestamp—are recognized as eligible for AirCover support.
- **SC-006**: Every stakeholder and downstream Stage 2 builder can inspect a single
  authoritative rulebook and sorted 60-ticket ledger that unambiguously specifies agent
  ownership, tool boundaries, and human escalation rules for all 60 tickets before midnight
  incident resolution.

## Assumptions

- All 60 tickets in the 16 November 2026 Lisbon export represent real stranded guests affected
  by check-in failures or host cancellations (40 originating from mass-cancelling host
  `HOST-4001` and 20 from other hosts).
- The 450 open Lisbon listings (`LST-100001`–`LST-100450`) and live LLM multi-agent runtime
  execution belong to Stage 2; Stage 1 delivers the authoritative ticket-handling rules,
  60-ticket classification, human escalation policy, and executable policy foundation that
  Stage 2 builds directly upon.
- Exception approval for spend above 120% of original nightly price (Laura Schmidt) is
  unavailable throughout 16 November 2026, making the 120% per-night ceiling a hard cap during
  this incident.
- The EUR 150 average uplift figure is an operational planning estimate rather than a per-guest
  hard cap; the binding constraints are the 120% per-night ceiling per booking and EUR 9,000
  cumulative uplift across all 60 tickets.
- Although guest messages in the incident CSV are transcribed in English, `guest_language`
  records each guest's preferred communication language for Stage 2 responses.
