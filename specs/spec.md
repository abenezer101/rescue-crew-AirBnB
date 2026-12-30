# Specification: Rescue Crew Ticket Handling & Multi-Agent Routing

**Feature ID:** `001-ticket-handling-rules`  
**Status:** Stage 1 — Rules, Classification, & Python Foundation  
**Source Data:** `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` (60 tickets)  
**Source Policy:** `docs/aircover_rebooking_and_refund_rules.md`

---

## 1. Problem Statement

On 16 November 2026, a wave of check-in failures and host cancellations (including 40 cancellations from a single host, `HOST-4001`) left 60 Airbnb guests stranded across 10 Lisbon neighborhoods. Rescue Crew must triage every ticket accurately and safely so that every guest receives a comparable bed, a lawful refund, or a live Trust & Safety specialist before midnight.

## 2. User Stories & Acceptance Criteria

### US-1: Safety Priority Gate & Immediate Human Hand-Off (P0)
- **As** a stranded guest in danger, injured, unwell, fearful, unaccompanied minor, or with nowhere safe to wait,
- **I need** my ticket routed straight to a live Trust & Safety responder without receiving an automated refund or booking hold,
- **So that** my immediate physical safety is handled by a trained human first.

**Acceptance Criteria:**
- AC-1.1: Safety detection runs first on `guest_message`, overriding `guest_requested` (`refund`, `rebooking`, `callback`, `other`).
- AC-1.2: All 6 Lisbon safety tickets (`LIS-TKT-0007`, `0015`, `0023`, `0034`, `0046`, `0055`) classify as `safety` with `requires_human_handoff = true`.
- AC-1.3: Attempting to call `issue_refund` or `hold_booking` on a `safety` ticket is rejected by the policy guard (`is_tool_allowed_for_ticket` returns `False`).
- AC-1.4: Frustrated/hyperbolic non-safety messages (`LIS-TKT-0005`, `0022`, `0041`) are not false-flagged as `safety`.

### US-2: Comparable-Home Rebooking Routing & Eligibility (P1)
- **As** a stranded guest who wants somewhere to stay in Lisbon,
- **I need** my ticket routed to the Rebooking Specialist with accurate AirCover comparable-home constraints,
- **So that** I am offered an available, properly sized home covering my full stay within the 120% nightly price ceiling.

**Acceptance Criteria:**
- AC-2.1: All 34 Lisbon rebooking tickets (including the 4 lockbox/unreachable-host tickets without `host_cancelled_at`, the 4 non-safety `callback` tickets, and the 2 non-safety `other` tickets) classify as `rebooking`.
- AC-2.2: `evaluate_comparable_listing` enforces all 5 hard tests: open listing ID `LST-100001..LST-100450`, full date coverage without gaps, `max_guests >= party_size`, `bedrooms >= original bedrooms`, `status == available`, and `nightly_price <= 1.20 * original_nightly_price`.
- AC-2.3: Same-neighborhood preference is surfaced for ranking without rejecting qualifying listings in other neighborhoods.
- AC-2.4: Non-safety `callback` tickets set `callback_requested = true` while staying with the Rebooking Specialist.

### US-3: Refund Routing & Strict Payment Cap Enforcement (P1)
- **As** a stranded guest who elects not to rebook (or for whom no comparable listing exists),
- **I need** the Refund Specialist to refund what I actually paid and close my stay,
- **So that** I get my money back accurately without violating policy limits.

**Acceptance Criteria:**
- AC-3.1: All 20 Lisbon refund tickets classify as `refund` and assign to `refund_specialist`.
- AC-3.2: `validate_refund_request` rejects any amount `< EUR 0.01`, any amount `> total_paid` (including promo-discounted `LIS-TKT-0028` where `total_paid = EUR 432.00 < 4 * EUR 120.00`), any refund combined with an active rebooking, and any refund on a `safety` ticket.

### US-4: Auditable 60-Ticket Sorting & Python Foundation (P1)
- **As** the engineering team building Stage 2 agents,
- **I need** a clean Python package, typed domain models, executable policy guardrails, sorted dataset artifact, and passing unit tests in GitHub,
- **So that** every downstream LLM specialist agent plugs directly into verified, deterministic rules.

## 3. Non-Functional Requirements
- **Zero external runtime dependencies** for the Stage 1 core policy engine (Python 3.11+ standard library only).
- **Exact currency precision** using `decimal.Decimal`.
- **100% deterministic test coverage** against all 60 Lisbon tickets and boundary policy cases.
