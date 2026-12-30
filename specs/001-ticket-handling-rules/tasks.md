---

description: "Actionable, dependency-ordered task list for Stranded Guest Ticket Handling Rules"
---

# Tasks: Stranded Guest Ticket Handling Rules

**Input**: Design documents from `/specs/001-ticket-handling-rules/`  
**Prerequisites**: [plan.md](./plan.md) (required), [spec.md](./spec.md) (required for user stories), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/tool-contracts.md](./contracts/tool-contracts.md), [quickstart.md](./quickstart.md)

**Tests**: Automated policy and 60-ticket classification tests ARE included because Principle VI of `.specify/memory/constitution.md` mandates 100% automated verification against all 60 real Lisbon Check-In Incident tickets.

**Organization**: Tasks are grouped by user story (`US1`, `US2`, `US3`) to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (`US1`, `US2`, `US3`)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/rescue_crew/`, `tests/`, `data/`, `docs/` at repository root (per `plan.md`)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, Python packaging, and canonical incident dataset placement

- [ ] T001 Create single-project repository directories (`data/`, `docs/`, `src/rescue_crew/`, `tests/`) per `plan.md`
- [ ] T002 Configure Python 3.11+ package metadata and CLI entrypoint `rescue-crew-sort` in `pyproject.toml`
- [ ] T003 [P] Add Python, virtual environment, test cache, and secret ignore rules in `.gitignore`
- [ ] T004 [P] Place canonical 60-ticket incident dataset at `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` and official AirCover ruling at `docs/aircover_rebooking_and_refund_rules.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core domain models, enumerations, and CSV ingestion required by all three user stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Implement core enumerations (`TicketType`, `AgentRole`, `ToolName`, `SafetyCondition`, `HumanEscalationReason`, `ListingStatus`) per `data-model.md` in `src/rescue_crew/models.py`
- [ ] T006 Implement `GuestTicket` dataclass and derived properties (`nights`, `max_comparable_nightly_price`) honoring field constraints in `data-model.md` (`GuestTicket.ticket_id`, `GuestTicket.opened_at`, `GuestTicket.reservation_id`, `GuestTicket.guest_name`, `GuestTicket.guest_language`, `GuestTicket.original_listing_id`, `GuestTicket.original_listing_title`, `GuestTicket.neighborhood`, `GuestTicket.property_type`, `GuestTicket.bedrooms`, `GuestTicket.party_size`, `GuestTicket.check_in_date`, `GuestTicket.check_out_date`, `GuestTicket.nightly_price`, `GuestTicket.total_paid`, `GuestTicket.host_id`, `GuestTicket.host_cancelled_at`, `GuestTicket.host_last_reply_at`, `GuestTicket.guest_requested`, `GuestTicket.guest_message`, `GuestTicket.expected_outcome`) in `src/rescue_crew/models.py`
- [ ] T007 [P] Implement `TriageDecision` dataclass honoring field constraints in `data-model.md` (`TriageDecision.ticket_id`, `TriageDecision.ticket_type`, `TriageDecision.assigned_agent`, `TriageDecision.requires_human_handoff`, `TriageDecision.safety_conditions`, `TriageDecision.human_escalation_reasons`, `TriageDecision.allowed_tools`, `TriageDecision.forbidden_tools`, `TriageDecision.callback_requested`, `TriageDecision.rationale`) in `src/rescue_crew/models.py`
- [ ] T008 Implement typed CSV ticket loader `load_tickets` parsing exact `Decimal` amounts and UTC ISO-8601 timestamps in `src/rescue_crew/tickets.py`
- [ ] T009 [P] Export public domain types and policy functions in `src/rescue_crew/__init__.py`

**Checkpoint**: Foundation ready — user story implementation can now proceed in priority order or in parallel

---

## Phase 3: User Story 1 - Immediate Human Safety Escalation (Priority: P1) 🎯 MVP

**Goal**: Detect all 5 AirCover safety conditions from `guest_message` before refund/rebooking logic runs, route all safety tickets solely to `safety_specialist` for live human hand-off, and programmatically forbid `issue_refund` and `hold_booking`.

**Independent Test**: Pass all 60 Lisbon tickets through safety detection and tool-permission guards; confirm all 6 genuine safety tickets (`LIS-TKT-0007`, `0015`, `0023`, `0034`, `0046`, `0055`) classify as `safety` with `requires_human_handoff=True`, block `issue_refund` and `hold_booking`, and produce 0 false positives on `LIS-TKT-0005`, `0022`, `0041`, and `0047`.

### Tests for User Story 1

- [ ] T010 [P] [US1] Add unit tests verifying all 6 Lisbon safety tickets require human hand-off and forbid `issue_refund` and `hold_booking` in `tests/test_rules_and_tickets.py`
- [ ] T011 [P] [US1] Add unit tests verifying figurative/angry/family false-positive traps (`LIS-TKT-0005`, `0022`, `0041`, `0047`) do not trigger safety escalation in `tests/test_rules_and_tickets.py`

### Implementation for User Story 1

- [ ] T012 [US1] Define least-privilege tool tables (`AGENT_ALLOWED_TOOLS`, `AGENT_FORBIDDEN_TOOLS`, `TICKET_TYPE_TO_AGENT`) and programmatic safety guard `is_tool_allowed_for_ticket` per `contracts/tool-contracts.md` in `src/rescue_crew/rules.py`
- [ ] T013 [US1] Implement contextual five-condition safety detector `detect_safety_conditions` and Safety Priority Gate inside `triage_ticket` honoring `data-model.md` (`TriageDecision.safety_conditions`, `TriageDecision.requires_human_handoff`, `TriageDecision.human_escalation_reasons`, `TriageDecision.allowed_tools`, `TriageDecision.forbidden_tools`) in `src/rescue_crew/tickets.py`
- [ ] T014 [P] [US1] Document Tier 1 mandatory human safety triggers, false-positive traps, and tool isolation rules in `docs/ticket_handling_rules.md`

**Checkpoint**: User Story 1 (Safety Priority Gate & hard tool isolation) is independently functional and verified

---

## Phase 4: User Story 2 - Comparable-Home Rebooking Routing and Eligibility (Priority: P2)

**Goal**: Verify AirCover eligibility (including non-cancelled lockouts), enforce all 5 comparable-home pass/fail tests with exact 120% nightly price precision, track uplift against the EUR 9,000 incident budget, and handle non-safety callbacks via `flag_callback`.

**Independent Test**: Verify all 60 tickets qualify (including the 4 lockbox/unreachable-host tickets without `host_cancelled_at`), all 34 rebooking tickets route to `rebooking_specialist` (with 4 non-safety callbacks flagged), `EUR 132.00` passes vs `EUR 132.01` fails on a `EUR 110.00` original stay, `on_hold` and `LST-200001` fail, and worst-case uplift stays within EUR 9,000.

### Tests for User Story 2

- [ ] T015 [P] [US2] Add unit tests for AirCover qualification across all 60 tickets including non-cancelled lockouts (`LIS-TKT-0003`, `0019`, `0038`, `0051`) in `tests/test_rules_and_tickets.py`
- [ ] T016 [P] [US2] Add unit tests for comparable-home 120% exact boundary (`EUR 132.00` pass vs `EUR 132.01` fail), `on_hold` status rejection, original listing ID rejection, non-safety callback flagging, and EUR 9,000 worst-case uplift bound in `tests/test_rules_and_tickets.py`

### Implementation for User Story 2

- [ ] T017 [P] [US2] Implement `OpenListing`, `QualificationResult`, and `ComparableHomeResult` dataclasses honoring field constraints in `data-model.md` (`OpenListing.listing_id`, `OpenListing.title`, `OpenListing.neighborhood`, `OpenListing.property_type`, `OpenListing.bedrooms`, `OpenListing.max_guests`, `OpenListing.available_from`, `OpenListing.available_to`, `OpenListing.nightly_price`, `OpenListing.status`, `QualificationResult.qualified`, `QualificationResult.reasons`, `ComparableHomeResult.is_comparable`, `ComparableHomeResult.failed_checks`, `ComparableHomeResult.same_neighborhood`, `ComparableHomeResult.estimated_uplift`) in `src/rescue_crew/models.py`
- [ ] T018 [US2] Implement `check_qualification`, `calculate_uplift`, and `evaluate_comparable_listing` enforcing `LST-100001`..`LST-100450`, full date coverage, guest/bedroom capacity, `available` status, and 120% exact decimal cap in `src/rescue_crew/rules.py`
- [ ] T019 [US2] Implement rebooking routing branch and non-safety `callback_requested` flagging in `triage_ticket` per `contracts/tool-contracts.md` in `src/rescue_crew/tickets.py`
- [ ] T020 [P] [US2] Document qualification paths, 5 comparable-home tests, EUR 9,000 uplift budget rules, and Tier 2/Tier 3 human escalation rules in `docs/ticket_handling_rules.md`

**Checkpoint**: User Stories 1 AND 2 both pass independently

---

## Phase 5: User Story 3 - Lawful Refund Routing and Payment Cap Enforcement (Priority: P3)

**Goal**: Route all non-safety explicit refund requests to `refund_specialist`, enforce strict `[EUR 0.01, total_paid]` refund caps (honoring promo discounts like `LIS-TKT-0028`), prohibit goodwill add-ons, and enforce one remedy per stay.

**Independent Test**: Route all 20 non-safety refund tickets to `refund_specialist` and verify `validate_refund_request` accepts `EUR 432.00` and partial amounts on promo-discounted `LIS-TKT-0028` while rejecting `EUR 432.01`, `EUR 480.00`, `EUR 0.00`, double remedies (`already_rebooked=True`), and any refund on a `safety` ticket.

### Tests for User Story 3

- [ ] T021 [P] [US3] Add unit tests for promo-code refund cap (`LIS-TKT-0028`), goodwill rejection, zero-amount rejection, one-remedy-per-stay enforcement, and safety-ticket refund blocking in `tests/test_rules_and_tickets.py`

### Implementation for User Story 3

- [ ] T022 [US3] Implement `validate_refund_request` enforcing `[EUR 0.01, GuestTicket.total_paid]` per `data-model.md` (`GuestTicket.total_paid`), single-remedy exclusion, and safety-ticket prohibition in `src/rescue_crew/rules.py`
- [ ] T023 [US3] Implement explicit refund routing branch in `triage_ticket` assigning `AgentRole.REFUND_SPECIALIST` with `ToolName.ISSUE_REFUND` only in `src/rescue_crew/tickets.py`
- [ ] T024 [P] [US3] Document refund cap, promo-code example (`LIS-TKT-0028`), and one-remedy-per-stay rules in `docs/ticket_handling_rules.md`

**Checkpoint**: All three user stories (Safety, Rebooking, Refund) are independently functional and verified

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Complete 60-ticket audit outputs, repository documentation, and end-to-end validation

- [ ] T025 Implement `export_sorted_summary` and CLI `main()` matching the `rescue-crew-sort` contract in `contracts/tool-contracts.md` to generate `data/sorted_tickets_summary.csv` from `src/rescue_crew/tickets.py`
- [ ] T026 [P] Add end-to-end 60-of-60 classification count and `expected_outcome` accuracy test (`34 rebooking`, `20 refund`, `6 safety`) in `tests/test_rules_and_tickets.py`
- [ ] T027 [P] Publish complete human-readable sorted breakdown of all 60 Lisbon tickets in `docs/sorted_lisbon_tickets.md`
- [ ] T028 [P] Update repository landing page with deliverables table, Spec Kit artifact links, and quickstart instructions in `README.md`
- [ ] T029 Run all validation scenarios from `specs/001-ticket-handling-rules/quickstart.md` and confirm 10/10 tests pass with 60/60 accuracy

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — starts immediately.
- **Foundational (Phase 2)**: Depends on Setup completion — blocks all user stories.
- **User Stories (Phases 3–5)**: Depend on Foundational completion; can proceed sequentially (`P1 -> P2 -> P3`) or in parallel.
- **Polish (Phase 6)**: Depends on Phases 3–5 being complete.

### User Story Dependencies

- **User Story 1 (P1 — MVP)**: Depends only on Phase 2; delivers safety-first triage and hard tool isolation independently.
- **User Story 2 (P2)**: Depends on Phase 2; extends `models.py`, `rules.py`, and `tickets.py` with qualification, comparable-home validation, and callback flagging.
- **User Story 3 (P3)**: Depends on Phase 2; enforces refund cap and single-remedy validation independently of rebooking inventory search.

### Parallel Opportunities

- Setup tasks `T003` and `T004` run in parallel.
- Foundational tasks `T007` and `T009` run in parallel with `T006` / `T008`.
- Within each user story, test tasks and `docs/ticket_handling_rules.md` documentation tasks marked `[P]` run in parallel with model/rule tasks in different files.
- Polish tasks `T026`, `T027`, and `T028` run in parallel once `T025` is complete.

---

## Parallel Example: User Story 2

```bash
# Run US2 tests and models in parallel:
Task: "T015 [P] [US2] Add qualification tests in tests/test_rules_and_tickets.py"
Task: "T017 [P] [US2] Implement OpenListing, QualificationResult, ComparableHomeResult in src/rescue_crew/models.py"
Task: "T020 [P] [US2] Document qualification and comparable-home rules in docs/ticket_handling_rules.md"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (User Story 1 — Immediate Human Safety Escalation).
3. Validate independently that 6/6 safety tickets block `issue_refund` and `hold_booking` with 0 false positives.

### Incremental Delivery

1. Deliver MVP (Safety Priority Gate + tool isolation).
2. Add User Story 2 (AirCover qualification + 5 comparable-home rules + callback flagging).
3. Add User Story 3 (Refund cap + promo-code accuracy + one-remedy-per-stay enforcement).
4. Finish Phase 6 (60-ticket sorted CSV/Markdown ledger + `quickstart.md` verification).
