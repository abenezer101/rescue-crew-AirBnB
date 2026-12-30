# Quickstart Validation Guide: FastMCP Booking Tools Server

**Feature**: `002-fastmcp-booking-tools`

## 1. Print All Six Registered FastMCP Tools & Descriptions

```bash
# PowerShell
$env:PYTHONPATH='src'; python -m rescue_crew.mcp_server --list-tools

# macOS / Linux / Git Bash
PYTHONPATH=src python -m rescue_crew.mcp_server --list-tools
```

**Expected Output**: Prints all 6 tools (`lookup_reservation`, `search_open_homes`,
`hold_booking`, `issue_refund`, `message_host`, `handoff_to_safety_agent`) with their
parameter schemas and rule-grounded descriptions.

## 2. Run the Complete Automated Test Suite (Stage 1 + Stage 2)

```bash
# PowerShell
$env:PYTHONPATH='src'; python -m unittest discover -s tests -v

# macOS / Linux / Git Bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

**Expected Outcome**: All Stage 1 policy/sorting tests and all Stage 2 FastMCP tool tests pass
with zero errors, verifying 450 open listings load cleanly, comparable-home filtering & ranking
work on real tickets, promo-code refund caps hold, and safety tickets block refunds/holds.

## 3. Run the FastMCP Server over Stdio (for MCP Clients / Agents)

```bash
$env:PYTHONPATH='src'; python -m rescue_crew.mcp_server
```
