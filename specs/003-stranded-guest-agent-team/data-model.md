# Data Model: Stranded Guest Support Agent Team

**Feature**: `003-stranded-guest-agent-team`

## `TicketExecutionResult` (`src/rescue_crew/batch_runner.py`)

| Field | Type | Description |
|---|---|---|
| `ticket_id` | `str` | `LIS-TKT-0001`..`LIS-TKT-0060` |
| `reservation_id` | `str` | `RES-2026-10001`..`RES-2026-10060` |
| `guest_name` | `str` | Guest full name |
| `guest_language` | `str` | Preferred language (`en`, `pt`, `es`, `fr`, `de`, `it`) |
| `guest_requested` | `str` | Guest's self-selected request (`rebooking`, `refund`, `callback`, `other`) |
| `expected_outcome` | `str` | Policy ground truth (`rebooking`, `refund`, `safety`) |
| `assigned_specialist` | `str` | Specialist that handled the ticket (`safety_agent`, `rebooking_agent`, `refund_agent`) |
| `outcome_type` | `str` | Executed remedy category (`safety`, `rebooking`, `refund`) |
| `tools_called` | `list[str]` | Ordered list of MCP tool names invoked during the ticket run |
| `remedy_id` | `str \| None` | `SAF-NNNN`, `HLD-NNNN`, or `RFD-NNNN` |
| `listing_id` | `str \| None` | Held replacement listing ID (`LST-100001`..`LST-100450`) if rebooked |
| `refund_amount_eur` | `str \| None` | Exact refund issued in EUR if refunded |
| `uplift_eur` | `str` | AirCover uplift spent in EUR (`"0.00"` if non-rebooking or cheaper home) |
| `host_messaged` | `bool` | Whether `message_host` was executed |
| `safety_conditions` | `list[str]` | Safety conditions recorded on `handoff_to_safety_agent` |
| `model_used` | `str` | OpenRouter model ID that processed the ticket |
| `final_response` | `str` | Final guest-facing message produced by the agent team |
| `policy_compliant` | `bool` | True iff zero safety/financial/remedy violations occurred |
| `policy_notes` | `list[str]` | Audit notes (e.g., mismatch spotlight, promo cap honored, zero-inventory fallback) |
