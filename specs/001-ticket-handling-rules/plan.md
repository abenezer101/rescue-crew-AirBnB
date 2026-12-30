# Implementation Plan: Stranded Guest Ticket Handling Rules

**Branch**: `001-ticket-handling-rules` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

**Note**: Generated via the `/speckit-plan` workflow against `.specify/memory/constitution.md` (v1.0.0).

## Summary

Establish the authoritative ticket-handling rulebook, human-escalation policy, 60-ticket Lisbon
incident classification, and Stage 1 Python policy engine for **Airbnb Rescue Crew**. The design
strictly separates deterministic policy enforcement (safety tool isolation, AirCover qualification,
exact 120% comparable-home math, `total_paid` refund caps, and single-remedy enforcement) from
Stage 2 LLM semantic reasoning so a guest in danger can never receive an automated refund or
booking hold prior to live Trust & Safety hand-off.

## Technical Context

**Language/Version**: Python 3.11+ (tested on Python 3.11.5)

**Primary Dependencies**: Python standard library only for runtime (`dataclasses`, `enum`, `decimal`, `datetime`, `csv`, `re`, `pathlib`); `pytest>=8.0.0` optional dev dependency (`unittest` works out-of-the-box)

**Storage**: Local CSV datasets under `data/` (`airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` input, `sorted_tickets_summary.csv` generated ledger); Stage 2 adds `airbnb_lisbon_open_listings_2026-11-16.csv`

**Testing**: `unittest` (standard library) and `pytest` (`tests/test_rules_and_tickets.py`)

**Target Platform**: Cross-platform CLI / Python library (Windows, macOS, Linux)

**Project Type**: Library + CLI + Policy Documentation

**Performance Goals**: Process and classify all 60 Lisbon tickets in <100ms locally; zero external network calls required for Stage 1 verification

**Constraints**: Exact `Decimal` currency arithmetic (zero float rounding errors on EUR 132.00 vs EUR 132.01); hard programmatic blocking of `issue_refund` and `hold_booking` on any `safety` ticket; EUR 9,000 total incident uplift budget

**Scale/Scope**: 60 real Lisbon Check-In Incident guest tickets (Stage 1) extending to 450 open Lisbon listings and 4 specialist agents (Stage 2)

## Constitution Check

*GATE: Evaluated before Phase 0 research and re-checked after Phase 1 design.*

| Principle | Pre-Design Status | Post-Design Status | How Satisfied |
|---|---|---|---|
| **I. Safety First — Always Human** | PASS | PASS | Safety Priority Gate runs first in `triage_ticket`, overriding `guest_requested` (`refund`, `rebooking`, `callback`, `other`) whenever any of the 5 safety conditions triggers. |
| **II. Hard Tool Isolation on Safety Tickets** | PASS | PASS | `is_tool_allowed_for_ticket` and `AGENT_FORBIDDEN_TOOLS` programmatically block `issue_refund`, `hold_booking`, and `search_open_listings` on `TicketType.SAFETY`; documented in `contracts/tool-contracts.md`. |
| **III. One Remedy Per Stay** | PASS | PASS | `validate_refund_request(..., already_rebooked=True)` rejects refunds on rebooked nights; Rebooking Specialist lacks `issue_refund` tool permission. |
| **IV. Exact Policy Math and Spend Discipline** | PASS | PASS | All prices, caps, uplifts, and refunds use `Decimal` quantized to `0.01`; enforces `<= 1.20 * nightly_price`, `[0.01, total_paid]`, and EUR 9,000 incident budget. |
| **V. Semantic Triage Over Fragile Keywords** | PASS | PASS | Baseline triage explicitly avoids figurative false positives (`LIS-TKT-0005`, `0022`, `0041`, `0047`), and Stage 2 LLM triage design defaults ambiguous safety signals to human hand-off. |
| **VI. Grounded in Real Incident Data & Automated Verification** | PASS | PASS | All 60 Lisbon tickets are loaded and verified (60/60 accuracy, 60/60 qualification, 10/10 policy tests) before commit. |

No constitution violations detected.

## Project Structure

### Documentation (this feature)

```text
specs/001-ticket-handling-rules/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/
│   └── tool-contracts.md # Phase 1 agent tool & CLI interface contracts
├── checklists/
│   └── requirements.md  # Spec quality validation checklist (/speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks command)
```

### Source Code (repository root)

```text
data/
├── airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv
└── sorted_tickets_summary.csv

docs/
├── aircover_rebooking_and_refund_rules.md
├── ticket_handling_rules.md
└── sorted_lisbon_tickets.md

src/
└── rescue_crew/
    ├── __init__.py
    ├── models.py
    ├── rules.py
    └── tickets.py

tests/
└── test_rules_and_tickets.py
```

**Structure Decision**: Single-project Python `src/` layout (`src/rescue_crew/` + `tests/`),
paired with stakeholder-readable operational rules in `docs/`, incident datasets in `data/`,
and Spec Kit feature artifacts in `specs/001-ticket-handling-rules/`. This keeps the repository
zero-dependency and immediately importable by Stage 2 multi-agent orchestrators.

## Complexity Tracking

No constitution violations or architectural complexity exceptions apply to this feature.
