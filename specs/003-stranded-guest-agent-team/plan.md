# Implementation Plan: Stranded Guest Support Agent Team

**Branch**: `003-stranded-guest-agent-team` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

**Note**: Generated via `/speckit-plan` against `.specify/memory/constitution.md` (v1.0.0).

## Summary

Build the **Stranded Guest Support Agent Team** using **LangGraph** (`langgraph`,
`langgraph-supervisor`, `langchain-mcp-adapters`, `langchain-openai`) connected to
**OpenRouter** (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL` from `.env`). A **Triage Supervisor**
sorts each stranded guest ticket and delegates to three focused, least-privilege specialists
(`safety_agent`, `rebooking_agent`, `refund_agent`) wired directly to our six FastMCP booking
tools (`src/rescue_crew/mcp_server.py`) over a persistent MCP stdio session. A batch runner
processes all 60 real Lisbon guest tickets against the shared 450-listing inventory and writes
`docs/lisbon_60_ticket_results_report.md` and `data/lisbon_60_ticket_run_results.json`.

## Technical Context

**Language/Version**: Python 3.11+ (`.venv` managed via `uv`)

**Primary Dependencies**: `langgraph`, `langgraph-supervisor`, `langchain-mcp-adapters`, `langchain-openai`, `mcp`, `python-dotenv`

**Storage**: Immutable CSVs (`data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`, `data/airbnb_lisbon_open_listings_2026-11-16.csv`); shared live MCP `BookingStore` state during batch execution; report outputs in `docs/lisbon_60_ticket_results_report.md` and `data/lisbon_60_ticket_run_results.json`

**Testing**: `unittest` / `pytest` (`tests/test_rules_and_tickets.py`, `tests/test_mcp_booking_tools.py`, `tests/test_agent_team.py`)

**Target Platform**: Cross-platform Python CLI batch runner + importable compiled LangGraph app for Stage 4 chat UI

**Project Type**: Multi-Agent Orchestrator + Batch Evaluator + Stage 4 Chat Engine

**Performance Goals**: Complete all 60 tickets reliably within free-tier OpenRouter rate limits using controlled pacing and retry backoff; keep deterministic unit tests <5s

**Constraints**: Zero secret leakage (`.env` gitignored); 0% safety leakage on all 6 safety tickets; 0 double-booked listings; 0 over-120% holds; 0 over-`total_paid` refunds; cumulative uplift `<= EUR 9,000.00`

**Scale/Scope**: 1 supervisor + 3 specialists + 6 MCP booking tools across 60 real Lisbon tickets and 450 real Lisbon open listings

## Constitution Check

| Principle | Pre-Design Status | Post-Design Status | How Satisfied |
|---|---|---|---|
| **I. Safety First — Always Human** | PASS | PASS | Supervisor prompt evaluates the 5 safety conditions first regardless of `guest_requested`; `safety_agent` handles all safety tickets via `handoff_to_safety_agent`. |
| **II. Hard Tool Isolation on Safety Tickets** | PASS | PASS | `safety_agent` only receives `lookup_reservation` and `handoff_to_safety_agent` in its MCP tool schema AND the FastMCP server enforces hard Python blocks underneath. |
| **III. One Remedy Per Stay** | PASS | PASS | `rebooking_agent` has no `issue_refund` tool; `refund_agent` has no `hold_booking` tool; FastMCP `BookingStore` blocks double remedies across agents. |
| **IV. Exact Policy Math and Spend Discipline** | PASS | PASS | FastMCP booking tools enforce exact `Decimal` 120% caps, `[EUR 0.01, total_paid]` bounds, and the EUR 9,000 cumulative uplift budget across the shared 60-ticket session. |
| **V. Semantic Triage Over Fragile Keywords** | PASS | PASS | LLM supervisor reads natural guest messages semantically while documented false-positive traps (`0005`, `0022`, `0041`, `0047`) are included in prompt guidance and tests. |
| **VI. Grounded in Real Incident Data & Automated Verification** | PASS | PASS | All 60 Lisbon tickets run against the real 450-listing FastMCP server; results report and automated tests verify 100% policy compliance. |

## Project Structure

### Documentation (this feature)

```text
specs/003-stranded-guest-agent-team/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── checklists/requirements.md
├── contracts/agent-team.md
└── tasks.md
```

### Source Code (repository root)

```text
src/rescue_crew/
├── agent_team.py      # OpenRouter ChatOpenAI factory, MCP tool loader, 3 specialists, compiled LangGraph supervisor
└── batch_runner.py    # 60-ticket runner over one persistent MCP stdio session + Markdown/JSON report generator

docs/
└── lisbon_60_ticket_results_report.md

data/
└── lisbon_60_ticket_run_results.json

tests/
└── test_agent_team.py
```

## Complexity Tracking

No constitution violations or complexity exceptions.
