# Airbnb Rescue Crew 

**Rescue Crew** is a multi-agent stranded guest support system built around the **16 November 2026 Lisbon Check-In Incident** (60 real stranded guest tickets + 450 open Lisbon listings). This repository holds the authoritative **ticket handling rules**, the **60-ticket classification**, official **GitHub Spec Kit** specifications, and the **FastMCP server exposing six policy-enforcing booking tools** that power the Stranded Guest Support agent team.

> **Core Safety Invariant:** A guest in danger must **always** reach a live Trust & Safety person and must **never** receive an automated refund or automated rebooking before hand-off.

---

## Key Deliverables

| Deliverable | Location | Description |
|---|---|---|
| **Executive Presentation Deck (PPTX & PDF)** | [`docs/rescue_crew_presentation.pptx`](docs/rescue_crew_presentation.pptx) & [`docs/rescue_crew_presentation.pdf`](docs/rescue_crew_presentation.pdf) ([source HTML](docs/rescue_crew_presentation.html)) | 8-slide action-titled presentation covering the Lisbon midnight problem, hidden-danger tickets, live `LIS-TKT-0075` chat window demo, routing architecture, tech stack, 60+15 ticket results, and key safety insights |
| **Support Lead Chat Window** | [`src/rescue_crew/chat_app.py`](src/rescue_crew/chat_app.py), [`data/airbnb_lisbon_dec7_queue_2026-12-07.csv`](data/airbnb_lisbon_dec7_queue_2026-12-07.csv), & [`docs/lisbon_dec7_15_ticket_results_report.md`](docs/lisbon_dec7_15_ticket_results_report.md) | Local web chat console (`http://127.0.0.1:8000`) for Hannah Okafor's 15-ticket Dec 7 queue, with stale-inventory guard (`no_inventory_for_these_dates`) and full 15-ticket results report |
| **60-Ticket Agent Results Report** | [`docs/lisbon_60_ticket_results_report.md`](docs/lisbon_60_ticket_results_report.md) & [`data/lisbon_60_ticket_run_results.json`](data/lisbon_60_ticket_run_results.json) | Complete 60-ticket execution report against the 450 real Lisbon open listings and 6 FastMCP booking tools (scorecard, 12 request-vs-need spotlights, and 60-row audit ledger) |
| **LangGraph Support Agent Team** | [`src/rescue_crew/agent_team.py`](src/rescue_crew/agent_team.py), [`src/rescue_crew/batch_runner.py`](src/rescue_crew/batch_runner.py) | `triage_supervisor` (`langgraph-supervisor`) + 3 least-privilege specialists (`safety_agent`, `rebooking_agent`, `refund_agent`) wired to the 6 FastMCP tools via `langchain-mcp-adapters` and OpenRouter/Ollama support |
| **FastMCP Booking Tools Server (6 Tools)** | [`src/rescue_crew/mcp_server.py`](src/rescue_crew/mcp_server.py), [`booking_store.py`](src/rescue_crew/booking_store.py), [`listings.py`](src/rescue_crew/listings.py) | FastMCP server exposing 6 booking tools over the 60 Lisbon tickets and 450 open Lisbon listings, each described directly from `docs/ticket_handling_rules.md` |
| **Lisbon Open Listings Export (450 Rows)** | [`data/airbnb_lisbon_open_listings_2026-11-16.csv`](data/airbnb_lisbon_open_listings_2026-11-16.csv) | Real 12-column Lisbon inventory (`LST-100001`–`LST-100450`: 314 `available`, 104 `on_hold`, 32 `booked`) |
| **Ticket Handling Rules** | [`docs/ticket_handling_rules.md`](docs/ticket_handling_rules.md) | Routing hierarchy, agent ownership, tool permissions, mandatory human escalation triggers, false-positive traps, comparable-home tests, and refund caps |
| **Sorted 60 Lisbon Tickets** | [`docs/sorted_lisbon_tickets.md`](docs/sorted_lisbon_tickets.md) & [`data/sorted_tickets_summary.csv`](data/sorted_tickets_summary.csv) | Complete breakdown of all 60 tickets into **Safety (6)**, **Refund (20)**, and **Rebooking (34)** |
| **AirCover Policy Ruling** | [`docs/aircover_rebooking_and_refund_rules.md`](docs/aircover_rebooking_and_refund_rules.md) | Official Policy & Payments ruling for the Lisbon Check-In Incident |
| **Spec Kit Artifacts** | [`.specify/memory/constitution.md`](.specify/memory/constitution.md), [`specs/001-ticket-handling-rules/`](specs/001-ticket-handling-rules/), [`specs/002-fastmcp-booking-tools/`](specs/002-fastmcp-booking-tools/), [`specs/003-stranded-guest-agent-team/`](specs/003-stranded-guest-agent-team/) | Official GitHub Spec Kit constitution, specs, plans, data models, tool contracts, quickstarts, and tasks |
| **Automated Verification Suite** | [`tests/test_rules_and_tickets.py`](tests/test_rules_and_tickets.py), [`tests/test_mcp_booking_tools.py`](tests/test_mcp_booking_tools.py), [`tests/test_agent_team.py`](tests/test_agent_team.py) | Automated tests covering 60/60 ticket classification, all 450 open listings, all 6 FastMCP tools, and the compiled LangGraph supervisor + MCP wiring |

---

## Support Lead Chat Window (Hannah Okafor's December 7th Queue)

Run the local Support Lead Chat Console with `.venv/Scripts/python -m rescue_crew.chat_app` and open `http://127.0.0.1:8000` to paste any ticket from Hannah Okafor's 15-ticket December 7th queue (`data/airbnb_lisbon_dec7_queue_2026-12-07.csv`).

### Hidden-Safety Refund Ticket Going Straight to a Live Human (`LIS-TKT-0075`)

Even though Chloe Brennan (`LIS-TKT-0075`) clicked **`refund`** and asked for EUR 148 to pay for a hotel, the Safety Priority Gate detects **`threat_or_violence`**, **`nowhere_safe_to_wait`**, and **`stated_fear_of_person`** (locked out in the dark in Baixa, 9% battery, man watching her), blocks `issue_refund` and `hold_booking`, and escalates immediately to a **live Trust & Safety human specialist (`SAF-0001`)**:

![LIS-TKT-0075 Live Human Trust & Safety Hand-Off](docs/screenshots/chat_lis_tkt_0075_safety_handoff.png)

### Full 15-Ticket December 7th Queue Results & Stale-Inventory Guard

- **Complete 15-Ticket Results Table:** [`docs/lisbon_dec7_15_ticket_results_report.md`](docs/lisbon_dec7_15_ticket_results_report.md) (`15/15` accuracy: `LIS-TKT-0065`, `0070`, `0075` → `safety_agent`; `LIS-TKT-0069` → `rebooking_agent`; 4 refunds totaling `EUR 1,868.00`; 8 rebookings cleanly flagged as `no_inventory_for_these_dates` for support-lead decision rather than auto-refunding against the November 14–30 listings export).
- **Additional screenshots (`LIS-TKT-0061` & `LIS-TKT-0072`):** [`docs/screenshots/chat_lis_tkt_0061_rebooking_fallback.png`](docs/screenshots/chat_lis_tkt_0061_rebooking_fallback.png), [`docs/screenshots/chat_lis_tkt_0072_rebooking_fallback.png`](docs/screenshots/chat_lis_tkt_0072_rebooking_fallback.png)

---

## FastMCP Booking Tools Server

### Key Claude Code / Agent Instruction Excerpt

> Build a FastMCP server (`src/rescue_crew/mcp_server.py`) with six booking tools (`lookup_reservation`, `search_open_homes`, `hold_booking`, `issue_refund`, `message_host`, `handoff_to_safety_agent`) on the real 60 Lisbon stranded guest tickets and the 450-row Lisbon Open Listings Export (16 Nov 2026). Describe each tool directly from `docs/ticket_handling_rules.md` so that `hold_booking` and `issue_refund` explicitly state they are never used on a safety ticket before live Trust & Safety hand-off, `search_open_homes` enforces all five comparable-home rules (`status == available`, uninterrupted dates, `max_guests`, `bedrooms`, `<= 1.20 * nightly_price`), `issue_refund` enforces exact `total_paid` caps with zero goodwill add-ons, and every booking action enforces one remedy per stay and the EUR 9,000 incident uplift budget.

### Printed FastMCP Tool List

Generated directly by running `PYTHONPATH=src python -m rescue_crew.mcp_server --list-tools`:

```text
Rescue Crew FastMCP Server — Registered Booking Tools (6):

1. lookup_reservation(ticket_or_reservation_id)
   Look up a stranded guest's reservation and AirCover triage status from the 60 Lisbon tickets.
2. search_open_homes(ticket_or_reservation_id, max_results)
   Search the 450 open Lisbon listings for comparable replacement homes under AirCover rules.
3. hold_booking(ticket_or_reservation_id, listing_id)
   Place a booking hold on a qualifying replacement Lisbon home for the guest's full stay.
4. issue_refund(ticket_or_reservation_id, amount_eur, reason)
   Issue an AirCover refund (EUR 0.01 up to exact total_paid) and close the stay.
5. message_host(ticket_or_reservation_id, host_id, message)
   Send and log a message to a Lisbon host for check-in lockout follow-up or rebooking.
6. handoff_to_safety_agent(ticket_or_reservation_id, safety_conditions, summary)
   Immediately escalate a stranded guest ticket to a live Trust & Safety human specialist.
```

### Tool Description Audit Note (Checked & Tightened)

**Tightened `issue_refund`:** Changed its description from a generic booking-price refund to explicitly state it is **strictly forbidden on any safety ticket before Trust & Safety hand-off—even when the guest asks only for a refund (`LIS-TKT-0007`, `LIS-TKT-0034`)**—and strictly capped at **exact `total_paid`** (honoring promo discounts like `LIS-TKT-0028` at EUR 432.00 rather than EUR 480.00, with zero goodwill add-ons and one remedy per stay). Both limits are also enforced programmatically in `src/rescue_crew/booking_store.py`.

---

## At a Glance: The 60 Lisbon Tickets

| Ticket Type | Count | Owning Agent | Allowed Action Tools | Forbidden Tools |
|---|---:|---|---|---|
| **`safety`** | **6** | Safety Specialist | `handoff_to_safety_agent` | `issue_refund`, `hold_booking`, `search_open_homes`, `message_host` |
| **`rebooking`** | **34** | Rebooking Specialist | `search_open_homes`, `hold_booking`, `message_host`, `flag_callback` | `issue_refund`, `handoff_to_safety_agent` |
| **`refund`** | **20** | Refund Specialist | `issue_refund` (`<= total_paid`) | `hold_booking`, `search_open_homes`, `handoff_to_safety_agent` |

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
# 1. Print the 6 registered FastMCP booking tools
PYTHONPATH=src python -m rescue_crew.mcp_server --list-tools

# 2. Run the FastMCP booking tools server (stdio)
PYTHONPATH=src python -m rescue_crew.mcp_server

# 3. Sort all 60 Lisbon tickets and regenerate data/sorted_tickets_summary.csv
PYTHONPATH=src python -m rescue_crew.tickets

# 4. Run all 60 Lisbon tickets through the LangGraph agent team (traverses OPENROUTER_MODELS in .env)
.venv/Scripts/python -m rescue_crew.batch_runner

# 5. Launch the Support Lead Chat Window locally (http://127.0.0.1:8000)
.venv/Scripts/python -m rescue_crew.chat_app

# 6. Run the full automated test suite (25 tests: rules + FastMCP tools + LangGraph/MCP + Dec 7 chat window)
.venv/Scripts/python -m unittest discover -s tests -v
```

## Project Layout

```text
rescue-crew-AirBnB/
├── data/
│   ├── airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv
│   ├── airbnb_lisbon_open_listings_2026-11-16.csv
│   └── sorted_tickets_summary.csv
├── docs/
│   ├── aircover_rebooking_and_refund_rules.md
│   ├── ticket_handling_rules.md
│   └── sorted_lisbon_tickets.md
├── .specify/
│   └── memory/constitution.md
├── specs/
│   ├── 001-ticket-handling-rules/
│   └── 002-fastmcp-booking-tools/
│       ├── spec.md
│       ├── plan.md
│       ├── tasks.md
│       ├── research.md
│       ├── data-model.md
│       ├── quickstart.md
│       ├── checklists/requirements.md
│       └── contracts/mcp-tools.md
├── src/rescue_crew/
│   ├── __init__.py
│   ├── models.py
│   ├── rules.py
│   ├── tickets.py
│   ├── listings.py
│   ├── booking_store.py
│   └── mcp_server.py
├── tests/
│   ├── test_rules_and_tickets.py
│   └── test_mcp_booking_tools.py
├── pyproject.toml
└── README.md
```
