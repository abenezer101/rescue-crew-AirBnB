# Agent Team Contract: LangGraph Supervisor & Specialists

**Feature**: `003-stranded-guest-agent-team`

## 1. Supervisor & Specialist Topology

```text
                    ┌───────────────────────────┐
   Guest Ticket ──► │    triage_supervisor      │  (LangGraph create_supervisor)
                    │  Reads message, enforces  │
                    │  Safety Priority Gate 1st │
                    └──────┬──────┬──────┬──────┘
                           │      │      │
          ┌────────────────┘      │      └────────────────┐
          ▼                       ▼                       ▼
┌───────────────────┐   ┌───────────────────┐   ┌───────────────────┐
│   safety_agent    │   │  rebooking_agent  │   │   refund_agent    │
│                   │   │                   │   │                   │
│ MCP Tools:        │   │ MCP Tools:        │   │ MCP Tools:        │
│ • lookup_res...   │   │ • lookup_res...   │   │ • lookup_res...   │
│ • handoff_to_     │   │ • search_open_... │   │ • issue_refund    │
│   safety_agent    │   │ • hold_booking    │   │                   │
│                   │   │ • message_host    │   │                   │
└───────────────────┘   └───────────────────┘   └───────────────────┘
          │                       │                       │
          └───────────────────────┴───────────────────────┘
                                  ▼
              FastMCP Server (src/rescue_crew/mcp_server.py)
              60 Lisbon Tickets + 450 Open Lisbon Listings
```

## 2. Reusable Entry Points (Ready for Stage 4 Chat UI)

- `create_openrouter_llm(model: str | None = None, temperature: float = 0.0) -> ChatOpenAI`
- `build_rescue_crew_graph(mcp_tools: list[BaseTool], supervisor_model=None, specialist_model=None)`
- `open_mcp_booking_session()` — async context manager opening a persistent stdio MCP session to `rescue_crew.mcp_server` and returning `(session, mcp_tools)`
- `run_single_ticket(app, ticket) -> TicketExecutionResult`
- `run_all_lisbon_tickets(limit: int | None = None) -> dict` (CLI: `rescue-crew-run` / `python -m rescue_crew.batch_runner`)
