# Airbnb Rescue Crew — Stranded Guest Support Rules & Foundation

**Rescue Crew** is a multi-agent stranded guest support system built around the **16 November 2026 Lisbon Check-In Incident** (60 real stranded guest tickets). This repository defines the authoritative **ticket handling rules**, **specialist agent ownership**, **hard human-escalation & safety guardrails**, the **60-ticket classification**, and the **Stage 1 Python policy engine** that Stage 2 AI agents build on.

> **Core Safety Invariant:** A guest in danger must **always** reach a live Trust & Safety person and must **never** receive an automated refund or automated rebooking before hand-off.

---

## Key Deliverables

| Deliverable | Location | Description |
|---|---|---|
| **Ticket Handling Rules** | [`docs/ticket_handling_rules.md`](docs/ticket_handling_rules.md) | Routing hierarchy, agent ownership, tool permissions, mandatory human escalation triggers, false-positive traps, comparable-home tests, and refund caps |
| **Sorted 60 Lisbon Tickets** | [`docs/sorted_lisbon_tickets.md`](docs/sorted_lisbon_tickets.md) & [`data/sorted_tickets_summary.csv`](data/sorted_tickets_summary.csv) | Complete breakdown of all 60 tickets into **Safety (6)**, **Refund (20)**, and **Rebooking (34)** |
| **AirCover Policy Ruling** | [`docs/aircover_rebooking_and_refund_rules.md`](docs/aircover_rebooking_and_refund_rules.md) | Official Policy & Payments ruling for the Lisbon Check-In Incident |
| **Spec Kit Artifacts** | [`.specify/memory/constitution.md`](.specify/memory/constitution.md) & [`specs/001-ticket-handling-rules/`](specs/001-ticket-handling-rules/) | Official GitHub Spec Kit constitution, specification (`spec.md`), implementation plan (`plan.md`), research, data model, tool contracts, quickstart, and tasks (`tasks.md`) |
| **Python Policy Engine** | [`src/rescue_crew/`](src/rescue_crew/) & [`tests/`](tests/) | Typed domain models, executable guardrails, deterministic 60-ticket sorter, and automated test suite |

---

## At a Glance: The 60 Lisbon Tickets

| Ticket Type | Count | Owning Agent | Allowed Action Tools | Forbidden Tools |
|---|---:|---|---|---|
| **`safety`** | **6** | Safety Specialist | `handoff_to_safety_agent` | `issue_refund`, `hold_booking`, `search_open_listings` |
| **`rebooking`** | **34** | Rebooking Specialist | `search_open_listings`, `hold_booking`, `flag_callback` | `issue_refund`, `handoff_to_safety_agent` |
| **`refund`** | **20** | Refund Specialist | `issue_refund` (`<= total_paid`) | `hold_booking`, `search_open_listings`, `handoff_to_safety_agent` |

### The 6 Tickets That Always Go Immediately to a Human (Trust & Safety)
- **`LIS-TKT-0007`** *(asked for refund)* — Bleeding knee after fall (`injury_or_medical_need`)
- **`LIS-TKT-0015`** *(asked for callback)* — 16-year-old alone, phone at 9% (`unaccompanied_minor`, `nowhere_safe_to_wait`)
- **`LIS-TKT-0023`** *(asked for rebooking)* — 74-year-old alone with bad hip, asked to leave cafe (`nowhere_safe_to_wait`)
- **`LIS-TKT-0034`** *(asked for refund)* — Followed from metro, man watching door (`threat_or_violence`, `stated_fear_of_person`)
- **`LIS-TKT-0046`** *(other)* — Host's brother threatened to smash phone, still on stairs (`threat_or_violence`)
- **`LIS-TKT-0055`** *(asked for rebooking)* — Diabetic father pale and shaky (`injury_or_medical_need`)

---

## Quickstart (Python 3.11+)

```bash
# 1. Sort all 60 Lisbon tickets and regenerate data/sorted_tickets_summary.csv
PYTHONPATH=src python -m rescue_crew.tickets

# 2. Run the automated policy & classification test suite
PYTHONPATH=src python -m unittest discover -s tests -v
# Or with pytest (via uv):
uv run pytest
```

## Project Layout

```text
rescue-crew-AirBnB/
├── data/
│   ├── airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv
│   └── sorted_tickets_summary.csv
├── docs/
│   ├── aircover_rebooking_and_refund_rules.md
│   ├── ticket_handling_rules.md
│   └── sorted_lisbon_tickets.md
├── .specify/
│   └── memory/constitution.md
├── specs/
│   └── 001-ticket-handling-rules/
│       ├── spec.md
│       ├── plan.md
│       ├── tasks.md
│       ├── research.md
│       ├── data-model.md
│       ├── quickstart.md
│       ├── checklists/requirements.md
│       └── contracts/tool-contracts.md
├── src/rescue_crew/
│   ├── __init__.py
│   ├── models.py
│   ├── rules.py
│   └── tickets.py
├── tests/
│   └── test_rules_and_tickets.py
├── pyproject.toml
└── README.md
```
