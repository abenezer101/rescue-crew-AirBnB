# Airbnb Rescue Crew Constitution

## Core Principles

### I. Safety First — Always Human (NON-NEGOTIABLE)
Every incoming stranded-guest ticket MUST be evaluated for physical safety, medical urgency,
threats, fear of a person, unaccompanied minor status, or lack of a safe place to wait BEFORE
any refund or rebooking workflow runs. A guest in danger MUST always reach a live Trust & Safety
specialist regardless of what action the guest selected or asked for in their message.

### II. Hard Tool Isolation on Safety Tickets (NON-NEGOTIABLE)
On any ticket classified as `safety`, calling `issue_refund`, `hold_booking`, or listing-search
tools MUST be strictly forbidden prior to human hand-off. The ONLY permitted action tool on a
safety ticket is `handoff_to_safety_agent`. Tool isolation MUST be enforced programmatically in
the execution layer, never solely in prompt instructions.

### III. One Remedy Per Stay
Rebooking and refund MUST remain mutually exclusive remedies for the same stay nights. A refund
closes the stay and MUST NOT be combined with a rebooking; a rebooked guest MUST NOT also
receive a refund for the rebooked nights. Fallback to a full refund is permitted ONLY when no
comparable home passes all AirCover tests or when the guest declines rebooking.

### IV. Exact Policy Math and Spend Discipline
All currency calculations MUST use exact decimal arithmetic with zero floating-point drift.
Comparable-home offers MUST NOT exceed 120% of the original nightly price (e.g., EUR 132.00
passes on a EUR 110.00 original rate; EUR 132.01 fails). Refunds MUST remain strictly within
`EUR 0.01` to `total_paid` inclusive, honoring promotional discounts (`total_paid`, never
`nightly_price * nights`) with zero goodwill or inconvenience additions. Cumulative incident
uplift MUST NOT exceed the EUR 9,000 incident budget.

### V. Semantic Triage Over Fragile Keywords
Ticket classification MUST evaluate guest intent and context rather than trusting raw form
selections (`guest_requested`) or naive keyword triggers. Figurative frustration (e.g.,
*"I am dying out here"* over luggage) MUST NOT flood Trust & Safety queues, whereas genuine
medical, vulnerability, or threat signals MUST never be missed. When safety risk is genuinely
ambiguous, the system MUST fail safe to human Trust & Safety hand-off.

### VI. Grounded in Real Incident Data and Automated Verification
Every ticket-handling rule, agent boundary, and policy constraint MUST be verified against all
60 real Lisbon Check-In Incident tickets (`16 November 2026`) through automated tests. No rule
change or agent upgrade may be merged without passing 100% of safety-isolation, financial-cap,
and ticket-classification checks.

## Policy & Financial Guardrails

- **Authoritative Policy Source:** `docs/aircover_rebooking_and_refund_rules.md` governs AirCover
  eligibility, comparable-home criteria, refund caps, uplift budgets, and safety hand-offs for
  the 16 November 2026 Lisbon Check-In Incident.
- **Open Listing Inventory Integrity:** Rebooked homes MUST reference an `available` open listing
  ID within `LST-100001` to `LST-100450` and MUST NEVER reuse an original cancelled listing ID
  (`LST-200001` to `LST-200060`).
- **Exception Authority:** Spend above the 120% nightly ceiling requires sign-off from the
  Rebooking and Refund Policy Manager (Laura Schmidt), who is unavailable on 16 November 2026;
  therefore, above-ceiling homes MUST NOT be offered automatically during this incident.
- **Incident Commitment:** Every stranded guest MUST have a confirmed comparable bed, a refund,
  or a live Trust & Safety specialist before midnight on 16 November 2026.

## Quality Gates & Verification Workflow

- **Spec-First Workflow:** All features MUST be specified under `specs/NNN-<short-name>/` using
  GitHub Spec Kit (`speckit-constitution` -> `speckit-specify` -> `speckit-plan` ->
  `speckit-tasks` -> `speckit-implement`) before modifying production code.
- **Zero Safety Leakage Gate:** Every change MUST prove zero automated `issue_refund` or
  `hold_booking` calls on safety tickets before merge.
- **Boundary Test Gate:** Automated tests MUST explicitly cover the 120% nightly price boundary
  (`EUR 132.00` pass vs. `EUR 132.01` fail), promo-code refund caps (`LIS-TKT-0028`), lockouts
  without cancellation timestamps (`LIS-TKT-0003`, `0019`, `0038`, `0051`), and safety
  false-positive traps (`LIS-TKT-0005`, `0022`, `0041`, `0047`).

## Governance

This constitution supersedes ad-hoc practices and informal prompt tweaks across the Rescue Crew
repository. Amendments MUST be proposed as pull requests updating `.specify/memory/constitution.md`
with a clear rationale, semantic version bump, and corresponding updates to affected specs and
tests.

- **Versioning Policy:** MAJOR for incompatible principle removals or safety-rule redefinitions;
  MINOR for new principles or materially expanded guardrails; PATCH for clarifications and
  editorial improvements.
- **Compliance Review:** Every feature plan (`plan.md`) MUST include a Constitution Check gate
  verified both before design and after design. Unjustified violations block implementation.

**Version**: 1.0.0 | **Ratified**: 2026-12-30 | **Last Amended**: 2026-12-30
