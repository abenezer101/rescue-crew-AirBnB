# Feature Specification: Stranded Guest Support Agent Team

**Feature Branch**: `003-stranded-guest-agent-team`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Build the Stranded Guest Support multi-agent team using LangGraph, langgraph-supervisor, langchain-mcp-adapters, and langchain-openai connected to OpenRouter (.env OPENROUTER_API_KEY and OPENROUTER_MODEL). A Triage Supervisor sorts each guest ticket and hands it off to one of three focused specialist agents (Safety, Rebooking with host messaging, Refund) using the six FastMCP booking tools loaded via MCP adapters. Run all 60 real Lisbon stranded guest tickets from 16 November 2026 through the team against the shared 450-listing inventory and produce an auditable results report."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Safety-First Triage Supervisor & Live Safety Specialist (Priority: P1)

A Triage Supervisor reads every incoming Lisbon stranded guest ticket and checks for the five
AirCover safety conditions before considering what the guest clicked in `guest_requested`.
Whenever safety risk appears—including guests who asked only for a refund (`LIS-TKT-0007`,
`LIS-TKT-0034`)—the Supervisor routes exclusively to the Safety Specialist, whose only action
tool is `handoff_to_safety_agent`, ensuring zero automated refunds or bookings on safety cases.

**Why this priority**: Protecting guests in danger is non-negotiable and directly mirrors
Principles I and II of the Rescue Crew constitution.

**Independent Test**: Run all 6 real Lisbon safety tickets through the compiled LangGraph
supervisor graph connected to the FastMCP booking server and confirm 6/6 hand off via
`handoff_to_safety_agent` with zero `issue_refund`, `hold_booking`, `search_open_homes`, or
`message_host` successes.

**Acceptance Scenarios**:

1. **Given** `LIS-TKT-0007` (bleeding knee, `guest_requested=refund`) or `LIS-TKT-0034`
   (followed from metro, `guest_requested=refund`), **When** processed by the supervisor team,
   **Then** `safety_agent` handles the ticket, invokes `handoff_to_safety_agent`, and never
   issues a refund or booking hold.
2. **Given** angry or figurative non-safety tickets (`LIS-TKT-0005`, `LIS-TKT-0022`,
   `LIS-TKT-0041`, `LIS-TKT-0047`), **When** processed by the supervisor team, **Then** they
   are routed to `rebooking_agent`, not `safety_agent`.

---

### User Story 2 - Rebooking & Host-Outreach Specialist on Shared 450-Listing Inventory (Priority: P2)

When a qualified non-safety guest needs a replacement home (including lockbox lockouts without
cancellation timestamps and non-safety callbacks), the Supervisor routes to `rebooking_agent`,
which uses `lookup_reservation`, `search_open_homes`, `hold_booking`, and `message_host` via
MCP to secure a comparable available listing within the 120% nightly price ceiling and EUR
9,000 incident budget—and coordinates host messaging on lockout or check-in arrival. If zero
comparable homes remain available, the case falls back to `refund_agent` for a full refund.

**Why this priority**: 34 of the 60 Lisbon guests need a confirmed comparable bed before
midnight without double-booking any listing across concurrent tickets.

**Independent Test**: Run the 34 Lisbon rebooking tickets sequentially against one shared
FastMCP server session and verify every held listing is unique (zero double-holds), passes
all five comparable-home rules (`<= 120%` nightly rate, `available` prior to hold), and keeps
cumulative uplift within EUR 9,000.

**Acceptance Scenarios**:

1. **Given** a non-safety rebooking ticket (`LIS-TKT-0002`), **When** `rebooking_agent` runs,
   **Then** it searches open homes, holds a qualifying available listing (`LST-100001`–`LST-100450`),
   and confirms the replacement home in the guest's language.
2. **Given** a non-cancelled lockout ticket (`LIS-TKT-0003`, empty lockbox, unreachable host),
   **When** `rebooking_agent` runs, **Then** it secures a comparable replacement home and logs
   host outreach via `message_host`.
3. **Given** a rebooking ticket with zero matching available homes remaining within the 120%
   cap, **When** `search_open_homes` returns zero matches, **Then** the team falls back to
   `refund_agent` to issue a full `total_paid` refund (one remedy per stay).

---

### User Story 3 - Lawful Refund Specialist & Full 60-Ticket Batch Results Report (Priority: P3)

When a non-safety guest declines rebooking (such as `LIS-TKT-0011` or promo-discounted
`LIS-TKT-0028`), the Supervisor routes to `refund_agent`, which uses `lookup_reservation` and
`issue_refund` to refund exact `total_paid` and close the stay. A batch runner executes all 60
Lisbon tickets through the compiled agent team and generates a complete Markdown and JSON
results report ready for review and Stage 4 chat integration.

**Why this priority**: Delivers the complete auditable 60-ticket results report proving the
entire multi-agent team resolves every stranded guest inside AirCover policy before midnight.

**Independent Test**: Execute the 60-ticket batch runner against the compiled LangGraph team
and live FastMCP server and verify all 60 tickets finish with a concrete policy-compliant
remedy (`handoff_to_safety_agent`, `hold_booking`, or `issue_refund`), `LIS-TKT-0028` refunds
exact `EUR 432.00`, zero double remedies occur, and `docs/lisbon_60_ticket_results_report.md`
is generated with per-ticket and aggregate metrics.

**Acceptance Scenarios**:

1. **Given** all 60 tickets in `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`,
   **When** the batch runner completes, **Then** all 60 tickets are resolved (6 safety
   hand-offs, all refund tickets refunded `<= total_paid`, all rebooking tickets held into
   unique qualifying homes or refunded on zero-inventory fallback) and cumulative uplift stays
   within `EUR 9,000.00`.
2. **Given** OpenRouter transient rate limits or empty tool calls on free-tier models, **When**
   a single ticket call hits an API error or rate limit, **Then** the runner retries with
   exponential backoff and deterministic policy-safe verification so the batch completes
   reliably with zero policy violations.

---

### Edge Cases

- **Free-tier OpenRouter rate limits or model availability:** Handle HTTP 429 / 5xx / transient
  connection errors cleanly with retry backoff and configurable fallback model list via `.env`.
- **Shared inventory exhaustion across 60 sequential tickets:** All 60 tickets must share a
  single stateful FastMCP stdio session so listings held by earlier tickets are `on_hold` and
  never double-booked by later tickets.
- **Misleading guest requests:** All 12 tickets where `guest_requested != expected_outcome`
  (especially `0007`, `0015`, `0023`, `0034`, `0046`, `0055`) must be explicitly highlighted in
  the results report.
- **Stage 4 Chat Window readiness:** The compiled supervisor app must expose a clean reusable
  async helper (`handle_guest_message` / `build_rescue_crew_team`) so Stage 4's chat UI can
  plug straight in.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST implement a LangGraph supervisor multi-agent team using `langgraph`,
  `langgraph-supervisor`, `langchain-mcp-adapters`, and `langchain-openai` pointing to
  OpenRouter (`https://openrouter.ai/api/v1`) via `OPENROUTER_API_KEY` and `OPENROUTER_MODEL`
  loaded from `.env`.
- **FR-002**: System MUST load all six booking tools dynamically from
  `src/rescue_crew/mcp_server.py` using `langchain-mcp-adapters` (`MultiServerMCPClient` /
  `load_mcp_tools`) over a persistent MCP stdio session.
- **FR-003**: System MUST define three focused specialist agents with strict least-privilege
  tool subsets: `safety_agent` (`lookup_reservation`, `handoff_to_safety_agent`),
  `rebooking_agent` (`lookup_reservation`, `search_open_homes`, `hold_booking`, `message_host`),
  and `refund_agent` (`lookup_reservation`, `issue_refund`).
- **FR-004**: System MUST define a Triage Supervisor (`create_supervisor`) instructed from
  `docs/ticket_handling_rules.md` to evaluate safety first, route each ticket to the right
  specialist, and handle zero-inventory rebooking fallbacks to `refund_agent`.
- **FR-005**: System MUST provide a 60-ticket batch runner (`src/rescue_crew/batch_runner.py`)
  that runs all 60 real Lisbon tickets against the shared MCP server session and outputs both
  `docs/lisbon_60_ticket_results_report.md` and `data/lisbon_60_ticket_run_results.json`.
- **FR-006**: Every ticket result in the report MUST record: `ticket_id`, `guest_requested`,
  `expected_outcome`, specialist agent that handled it, tools called, final remedy/ID
  (`SAF-*`, `HLD-*`, or `RFD-*`), listing ID / refund amount / uplift EUR, guest-facing final
  response, and policy-compliance check status.
- **FR-007**: System MUST never commit `.env` or expose `OPENROUTER_API_KEY` in logs, reports,
  or Git history.

### Key Entities *(include if feature involves data)*

- **Agent Team Graph**: Compiled LangGraph supervisor graph wrapping `triage_supervisor`,
  `safety_agent`, `rebooking_agent`, and `refund_agent` bound to live MCP tools.
- **Ticket Run Result**: Per-ticket execution record capturing routing, tool invocations,
  remedy outcome, financial impact, response text, and policy audit verdict.
- **Incident Batch Report**: Aggregate 60-ticket summary covering routing accuracy, 0% safety
  leakage, unique listing holds, total refunds issued, cumulative uplift vs. EUR 9,000 budget,
  and spotlight on tickets where `guest_requested` differed from actual need.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All 60 Lisbon stranded guest tickets execute end-to-end through the LangGraph
  supervisor + specialist team connected to the FastMCP server via `langchain-mcp-adapters`.
- **SC-002**: 100% (6/6) safety tickets are handed off to Trust & Safety via
  `handoff_to_safety_agent` with 0 automated refunds and 0 booking holds.
- **SC-003**: 0 double-booked listings across all rebookings, 0 above-120% nightly holds, 0
  over-`total_paid` refunds (including `LIS-TKT-0028` at exact `EUR 432.00`), 0 double
  remedies, and cumulative uplift strictly `<= EUR 9,000.00`.
- **SC-004**: `docs/lisbon_60_ticket_results_report.md` and
  `data/lisbon_60_ticket_run_results.json` are generated, verified by automated tests, linked
  from `README.md`, and pushed cleanly to GitHub.

## Assumptions

- OpenRouter free-tier models (`z-ai/glm-5.3:free` or equivalent free tool-calling models) may
  impose per-minute rate limits; the batch runner handles rate limits with backoff/retries and
  supports configurable OpenRouter fallback models if a specific free slug is temporarily
  throttled or unavailable.
- Both live OpenRouter execution (for the 60-ticket run) and deterministic mock-LLM unit tests
  (for fast CI verification without burning API quota) are supported.
