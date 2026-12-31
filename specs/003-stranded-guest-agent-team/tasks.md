---

description: "Actionable, dependency-ordered task list for Stranded Guest Support Agent Team"
---

# Tasks: Stranded Guest Support Agent Team

**Input**: Design documents from `/specs/003-stranded-guest-agent-team/`  
**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/agent-team.md](./contracts/agent-team.md), [quickstart.md](./quickstart.md)

---

## Phase 1: Setup & Environment Configuration

- [ ] T001 Add `langgraph`, `langgraph-supervisor`, `langchain-mcp-adapters`, `langchain-openai`, and `python-dotenv` to `pyproject.toml` and sync `.venv` via `uv`
- [ ] T002 [P] Create `.env.example` documenting `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, and optional `OPENROUTER_SPECIALIST_MODEL` (while keeping `.env` gitignored)

## Phase 2: Foundational OpenRouter & MCP Tool Integration

- [ ] T003 Implement OpenRouter `ChatOpenAI` factory (`create_openrouter_llm`) and persistent FastMCP stdio session loader (`open_mcp_booking_session` via `langchain_mcp_adapters.tools.load_mcp_tools`) in `src/rescue_crew/agent_team.py`
- [ ] T004 [P] Implement least-privilege tool partitioning (`partition_specialist_tools`) enforcing `safety_agent`, `rebooking_agent`, and `refund_agent` tool boundaries per `contracts/agent-team.md` in `src/rescue_crew/agent_team.py`

## Phase 3: User Story 1 - Safety-First Triage Supervisor & Safety Specialist (Priority: P1) 🎯 MVP

- [ ] T005 [US1] Implement `safety_agent` and `triage_supervisor` (`create_supervisor`) with AirCover Safety Priority Gate prompts in `src/rescue_crew/agent_team.py`
- [ ] T006 [P] [US1] Add automated graph test confirming `safety_agent` receives only `lookup_reservation` and `handoff_to_safety_agent` and handles `LIS-TKT-0007` / `LIS-TKT-0034` with zero refunds or holds in `tests/test_agent_team.py`

## Phase 4: User Story 2 - Rebooking & Host-Outreach Specialist (Priority: P2)

- [ ] T007 [US2] Implement `rebooking_agent` with `lookup_reservation`, `search_open_homes`, `hold_booking`, and `message_host` tools and zero-inventory fallback guidance in `src/rescue_crew/agent_team.py`
- [ ] T008 [P] [US2] Add automated graph test verifying `rebooking_agent` searches real 450 listings, holds unique comparable homes, and logs lockout host outreach in `tests/test_agent_team.py`

## Phase 5: User Story 3 - Refund Specialist & 60-Ticket Batch Report (Priority: P3)

- [ ] T009 [US3] Implement `refund_agent` with `lookup_reservation` and `issue_refund` tools enforcing exact `total_paid` caps in `src/rescue_crew/agent_team.py`
- [ ] T010 [US3] Implement 60-ticket batch runner, trace extractor (`TicketExecutionResult` per `data-model.md`), retry/checkpoint handling, and Markdown/JSON report generator in `src/rescue_crew/batch_runner.py`
- [ ] T011 [US3] Execute live OpenRouter batch run across all 60 real Lisbon tickets against the shared 450-listing FastMCP session, generating `docs/lisbon_60_ticket_results_report.md` and `data/lisbon_60_ticket_run_results.json`
- [ ] T012 [P] [US3] Add automated tests verifying `refund_agent`, `LIS-TKT-0028` promo cap, and the generated 60-ticket results report invariants in `tests/test_agent_team.py`

## Phase 6: Polish & GitHub Delivery

- [ ] T013 Update `README.md` with Stage 3 LangGraph supervisor architecture, quickstart commands, and direct link to `docs/lisbon_60_ticket_results_report.md`
- [ ] T014 Run full test suite (`tests/test_rules_and_tickets.py`, `tests/test_mcp_booking_tools.py`, `tests/test_agent_team.py`), verify zero leaked secrets, commit, and push to GitHub
