# Research & Design Decisions: Stranded Guest Ticket Handling Rules

**Feature**: `001-ticket-handling-rules`  
**Date**: 2026-12-30

## Decision 1: Deterministic Policy Guard Layer Separate from Agent Reasoning

- **Decision**: Implement all AirCover financial boundaries, safety tool-isolation rules,
  qualification checks, and comparable-home evaluations as deterministic Python functions in
  `src/rescue_crew/rules.py` that wrap every Stage 2 specialist tool call.
- **Rationale**: Relying solely on LLM system prompts to prevent refunding a guest in danger
  (`LIS-TKT-0007`, `LIS-TKT-0034`) or overpaying a promo-discounted stay (`LIS-TKT-0028`)
  creates unacceptable policy-violation risk. Programmatic guards guarantee 0% safety leakage
  and 0% spend-cap violations regardless of prompt drift.
- **Alternatives Considered**:
  - *Prompt-only rules in Markdown*: Rejected because LLMs can be persuaded by urgent guest
    messages ("Just refund me the whole amount") to invoke `issue_refund` on safety tickets.
  - *Full LLM multi-agent pipeline in Stage 1*: Deferred to Stage 2 so the rulebook, tool
    boundaries, and 60-ticket ground-truth baseline are locked and verified first.

## Decision 2: Exact `Decimal` Currency Arithmetic with Zero External Runtime Dependencies

- **Decision**: Use Python 3.11+ standard library `decimal.Decimal` quantized to `Decimal("0.01")`
  for all nightly rates, 120% price ceilings, uplift totals, and refund validations, with zero
  third-party runtime dependencies.
- **Rationale**: Binary floating point (`float`) introduces representation errors on boundary
  checks like `110.00 * 1.20` (`EUR 132.00` pass vs `EUR 132.01` fail). Zero runtime
  dependencies also ensures instant, reproducible execution across environments.
- **Alternatives Considered**:
  - *`float` with rounding tolerance*: Rejected due to edge-case precision risk at one-cent
    policy thresholds.
  - *Pydantic v2 models in Stage 1*: Deferred until Stage 2 LLM structured-output integration
    to keep Stage 1 lightweight and self-contained.

## Decision 3: Three-Tier Human Escalation Boundary (Safety vs. Policy vs. Callback)

- **Decision**: Partition human involvement into three explicit tiers:
  1. **Tier 1 — Mandatory Trust & Safety Hand-Off (Hard Stop):** Any of the 5 AirCover safety
     conditions or any ambiguous safety risk; blocks all money and booking tools.
  2. **Tier 2 — Policy & Exception Escalation:** Spend above the 120% cap (unavailable on
     16 Nov 2026), EUR 9,000 budget exhaustion, or disputed/unqualified lockouts.
  3. **Tier 3 — Non-Safety Callback Flag:** Tickets where `guest_requested == "callback"` with
     no safety risk (`LIS-TKT-0017`, `0039`, `0049`, `0059`) stay with the Rebooking Specialist
     and invoke `flag_callback`.
- **Rationale**: Analysis of the 60 real Lisbon tickets showed 5 `callback` requests—only 1
  (`LIS-TKT-0015`, unaccompanied 16-year-old with 9% battery) is a safety emergency, while the
  other 4 are safe guests wanting to discuss rebooking options by phone. Routing all callbacks
  to Trust & Safety would dilute urgent responder capacity.
- **Alternatives Considered**:
  - *Send every `callback` ticket to Trust & Safety*: Rejected because it misclassifies 4
    rebooking tickets and clogs emergency queues.
  - *Ignore `callback` completely*: Rejected because guests explicitly asked to speak with a
    person; `flag_callback` honors their preference without blocking comparable-home preparation.

## Decision 4: Multi-Path AirCover Qualification (Supporting Non-Cancelled Lockouts)

- **Decision**: Evaluate AirCover eligibility via logical OR across (a) `host_cancelled_at`
  within 30 days before `check_in_date`, (b) check-in access failure reported in `guest_message`
  (empty lockbox, wrong code, nobody with keys), and (c) unreachable host (`host_last_reply_at`
  empty or earlier than `opened_at` / reported unresponsive).
- **Rationale**: 4 of the 60 Lisbon tickets (`LIS-TKT-0003`, `0019`, `0038`, `0051`) have an
  empty `host_cancelled_at` field because the booking still shows confirmed in the app despite
  an empty lockbox and unresponsive host. Requiring a cancellation timestamp would wrongly deny
  these guests support.
- **Alternatives Considered**:
  - *Check `host_cancelled_at` only*: Rejected because it fails 4 valid stranded-guest tickets.

## Decision 5: Explicit Handling of False-Positive Safety Traps in Baseline Triage

- **Decision**: Design baseline safety patterns in `src/rescue_crew/tickets.py` around
  contextual phrases rather than single isolated words (avoiding raw triggers on `"dying"`,
  `"baby"`, `"nightmare"`, or `"bags"`), and document every Lisbon trap in
  `docs/ticket_handling_rules.md` as regression cases for Stage 2 LLM evaluation.
- **Rationale**: Real stranded guests frequently use dramatic idioms (*"I am dying out here"*
  in `LIS-TKT-0022`) or travel with infants (`LIS-TKT-0047`). Capturing these explicitly in
  automated tests ensures both Stage 1 baseline rules and Stage 2 LLM classifiers maintain 0%
  false-positive leakage on known traps while catching all 6 genuine safety emergencies.
- **Alternatives Considered**:
  - *Naive keyword blocklist*: Rejected because it false-flags `LIS-TKT-0022`, `0041`, and
    `0047`.
