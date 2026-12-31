# Research & Design Decisions: Stranded Guest Support Agent Team

**Feature**: `003-stranded-guest-agent-team`  
**Date**: 2026-12-30

## Decision 1: LangGraph Supervisor (`create_supervisor`) + OpenRouter `ChatOpenAI`

- **Decision**: Use `langgraph_supervisor.create_supervisor` with `langgraph.prebuilt.create_react_agent`
  specialists and `langchain_openai.ChatOpenAI(base_url="https://openrouter.ai/api/v1", ...)`.
- **Rationale**: Matches the required multi-agent supervisor pattern cleanly, supports optional
  separate supervisor vs. specialist OpenRouter models (`OPENROUTER_MODEL`,
  `OPENROUTER_SPECIALIST_MODEL`), and produces a compiled LangGraph app directly reusable by
  the Stage 4 chat UI.
- **Alternatives Considered**:
  - *Custom manual `StateGraph` routing loop*: Rejected because `langgraph-supervisor` provides
    standardized supervisor-to-specialist hand-off tools and message state tracking out of the box.

## Decision 2: Single Persistent MCP Stdio Session via `langchain-mcp-adapters`

- **Decision**: Open one persistent `mcp.ClientSession` over stdio to
  `python -m rescue_crew.mcp_server` and call `langchain_mcp_adapters.tools.load_mcp_tools(session)`
  once for the entire 60-ticket batch run.
- **Rationale**: Opening a fresh MCP server per ticket would reset the in-memory `BookingStore`,
  allowing two stranded guests to hold the same Lisbon listing and losing cumulative uplift
  budget tracking across the 60 tickets. One persistent stdio session guarantees realistic,
  conflict-free inventory state across all 60 guests.
- **Alternatives Considered**:
  - *Stateless per-ticket `MultiServerMCPClient.get_tools()` calls*: Rejected because each tool
    call spawns a fresh stdio process when not using a persistent session, resetting listing holds.

## Decision 3: Strict Least-Privilege Tool Partitioning + Server-Side Policy Guardrails

- **Decision**: Filter the 6 MCP tools loaded from `rescue-crew-booking-tools` into three
  disjoint specialist toolsets:
  - `safety_agent`: `lookup_reservation`, `handoff_to_safety_agent`
  - `rebooking_agent`: `lookup_reservation`, `search_open_homes`, `hold_booking`, `message_host`
  - `refund_agent`: `lookup_reservation`, `issue_refund`
- **Rationale**: Defense-in-depth—each specialist literally cannot see forbidden tools in its
  LLM tool schema, AND the FastMCP server independently enforces the same rules in Python.
- **Alternatives Considered**:
  - *Give all 6 tools to every specialist*: Rejected because it violates least privilege and
    increases tool-selection errors on free-tier LLMs.

## Decision 4: Resilient OpenRouter Rate-Limit & Model-Availability Handling

- **Decision**: Implement automatic retry with exponential backoff on HTTP 429/5xx errors and
  configurable OpenRouter fallback models if the primary free-tier slug is temporarily
  throttled or unavailable, logging the exact model used per ticket in the report.
- **Rationale**: Free-tier OpenRouter models can rate-limit or momentarily drop during a
  60-ticket sequential batch; structured retries keep the batch reliable without hiding which
  model handled each ticket.
