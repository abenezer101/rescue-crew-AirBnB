# Implementation Plan: FastMCP Booking Tools Server

**Branch**: `002-fastmcp-booking-tools` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

**Note**: Generated via the `/speckit-plan` workflow against `.specify/memory/constitution.md` (v1.0.0).

## Summary

Build the **Rescue Crew FastMCP server** (`src/rescue_crew/mcp_server.py`) exposing six
policy-enforcing booking tools (`lookup_reservation`, `search_open_homes`, `hold_booking`,
`issue_refund`, `message_host`, `handoff_to_safety_agent`) backed by a stateful in-memory
`BookingStore` (`src/rescue_crew/booking_store.py`) loaded from the 60 real Lisbon stranded
guest tickets and the 450-row Lisbon Open Listings Export (`data/airbnb_lisbon_open_listings_2026-11-16.csv`).
Every tool docstring is derived directly from `docs/ticket_handling_rules.md` and every
mutation enforces AirCover guardrails programmatically via `src/rescue_crew/rules.py`.

## Technical Context

**Language/Version**: Python 3.11+ (tested on Python 3.11.5)

**Primary Dependencies**: `mcp>=1.0.0` (`mcp.server.fastmcp.FastMCP`), Python standard library (`dataclasses`, `decimal`, `datetime`, `csv`, `json`, `pathlib`)

**Storage**: Immutable canonical CSV files (`data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`, `data/airbnb_lisbon_open_listings_2026-11-16.csv`) loaded into an in-memory `BookingStore` ledger per server instance

**Testing**: `unittest` / `pytest` (`tests/test_rules_and_tickets.py` + `tests/test_mcp_booking_tools.py`)

**Target Platform**: Cross-platform MCP stdio server + importable Python module + CLI tool-list printer

**Project Type**: FastMCP Server + Library + CLI

**Performance Goals**: Load 60 tickets + 450 listings and evaluate comparable-home searches in <50ms

**Constraints**: Exact `Decimal` currency math; zero safety leakage on all 6 safety tickets; strict 120% nightly price cap; strict `total_paid` refund cap; EUR 9,000 incident uplift budget; zero double-booking of `on_hold` listings

**Scale/Scope**: 60 stranded guest tickets, 450 open Lisbon listings (12 columns), 6 FastMCP booking tools

## Constitution Check

*GATE: Evaluated before Phase 0 research and re-checked after Phase 1 design.*

| Principle | Pre-Design Status | Post-Design Status | How Satisfied |
|---|---|---|---|
| **I. Safety First — Always Human** | PASS | PASS | `BookingStore` evaluates `triage_ticket()` on every reservation lookup and mutating call; `handoff_to_safety_agent` escalates immediately and locks the stay. |
| **II. Hard Tool Isolation on Safety Tickets** | PASS | PASS | `hold_booking`, `issue_refund`, `search_open_homes`, and `message_host` refuse execution on any `TicketType.SAFETY` ticket and direct callers to `handoff_to_safety_agent`. |
| **III. One Remedy Per Stay** | PASS | PASS | `BookingStore` tracks per-reservation holds and refunds; `issue_refund` fails on held stays and `hold_booking` fails on refunded stays. |
| **IV. Exact Policy Math and Spend Discipline** | PASS | PASS | Exact `Decimal` checks for `<= 1.20 * nightly_price`, `[EUR 0.01, total_paid]`, and cumulative uplift `<= EUR 9,000.00`. |
| **V. Semantic Triage Over Fragile Keywords** | PASS | PASS | Reuses verified `triage_ticket` baseline (60/60 accuracy, 0 false positives) and supports explicit `ambiguous_safety_signal` in `handoff_to_safety_agent`. |
| **VI. Grounded in Real Incident Data & Automated Verification** | PASS | PASS | All 450 open listings and 60 real tickets are verified end-to-end through `tests/test_mcp_booking_tools.py`. |

No constitution violations detected.

## Project Structure

### Documentation (this feature)

```text
specs/002-fastmcp-booking-tools/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── mcp-tools.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
data/
├── airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv
├── airbnb_lisbon_open_listings_2026-11-16.csv
└── sorted_tickets_summary.csv

src/rescue_crew/
├── __init__.py
├── models.py          # Updated OpenListing for all 12 real CSV columns (host_id, instant_book, rating)
├── rules.py           # Added Lisbon neighborhood adjacency helper + MESSAGE_HOST tool permission
├── tickets.py         # Unchanged Stage 1 triage & 60-ticket sorter
├── listings.py        # Loader & neighborhood-ranked comparable search for 450 open Lisbon listings
├── booking_store.py   # Stateful policy-enforcing ledger for holds, refunds, messages, safety hand-offs
└── mcp_server.py      # FastMCP server registering all 6 rule-described tools + --list-tools printer

tests/
├── test_rules_and_tickets.py
└── test_mcp_booking_tools.py
```

**Structure Decision**: Clean separation between CSV loading (`listings.py`), stateful policy
enforcement (`booking_store.py`), and FastMCP protocol registration (`mcp_server.py`) so every
tool can be tested deterministically both through FastMCP and directly in unit tests.

## Complexity Tracking

No constitution violations or complexity exceptions.
