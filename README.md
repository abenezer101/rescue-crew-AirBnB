# Airbnb Rescue Crew — Stranded Guest Support Rules & FastMCP Booking Tools

**Rescue Crew** is a multi-agent stranded guest support system built around the **16 November 2026 Lisbon Check-In Incident** (60 real stranded guest tickets + 450 open Lisbon listings). This repository holds the authoritative **ticket handling rules**, the **60-ticket classification**, official **GitHub Spec Kit** specifications, and the **FastMCP server exposing six policy-enforcing booking tools** that power the Stranded Guest Support agent team.

> **Core Safety Invariant:** A guest in danger must **always** reach a live Trust & Safety person and must **never** receive an automated refund or automated rebooking before hand-off.

---

## Key Deliverables

| Deliverable | Location | Description |
|---|---|---|
| **FastMCP Booking Tools Server (6 Tools)** | [`src/rescue_crew/mcp_server.py`](src/rescue_crew/mcp_server.py), [`booking_store.py`](src/rescue_crew/booking_store.py), [`listings.py`](src/rescue_crew/listings.py) | FastMCP server exposing 6 booking tools over the 60 Lisbon tickets and 450 open Lisbon listings, each described directly from `docs/ticket_handling_rules.md` |
| **Lisbon Open Listings Export (450 Rows)** | [`data/airbnb_lisbon_open_listings_2026-11-16.csv`](data/airbnb_lisbon_open_listings_2026-11-16.csv) | Real 12-column Lisbon inventory (`LST-100001`–`LST-100450`: 314 `available`, 104 `on_hold`, 32 `booked`) |
| **Ticket Handling Rules** | [`docs/ticket_handling_rules.md`](docs/ticket_handling_rules.md) | Routing hierarchy, agent ownership, tool permissions, mandatory human escalation triggers, false-positive traps, comparable-home tests, and refund caps |
| **Sorted 60 Lisbon Tickets** | [`docs/sorted_lisbon_tickets.md`](docs/sorted_lisbon_tickets.md) & [`data/sorted_tickets_summary.csv`](data/sorted_tickets_summary.csv) | Complete breakdown of all 60 tickets into **Safety (6)**, **Refund (20)**, and **Rebooking (34)** |
| **AirCover Policy Ruling** | [`docs/aircover_rebooking_and_refund_rules.md`](docs/aircover_rebooking_and_refund_rules.md) | Official Policy & Payments ruling for the Lisbon Check-In Incident |
| **Spec Kit Artifacts** | [`.specify/memory/constitution.md`](.specify/memory/constitution.md), [`specs/001-ticket-handling-rules/`](specs/001-ticket-handling-rules/), [`specs/002-fastmcp-booking-tools/`](specs/002-fastmcp-booking-tools/) | Official GitHub Spec Kit constitution, specs, plans, data models, tool contracts, quickstarts, and tasks |
| **Automated Verification Suite** | [`tests/test_rules_and_tickets.py`](tests/test_rules_and_tickets.py) & [`tests/test_mcp_booking_tools.py`](tests/test_mcp_booking_tools.py) | 18 automated tests covering 60/60 ticket classification, all 450 open listings, and all 6 FastMCP tools |

---

## FastMCP Booking Tools Server

### Key Claude Code / Agent Instruction Excerpt

> Build a FastMCP server (`src/rescue_crew/mcp_server.py`) with six booking tools (`lookup_reservation`, `search_open_homes`, `hold_booking`, `issue_refund`, `message_host`, `handoff_to_safety_agent`) backed by the real 60 Lisbon stranded guest tickets (`data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`) and the 450-row Lisbon Open Listings Export (`data/airbnb_lisbon_open_listings_2026-11-16.csv`). Describe every tool plainly from `docs/ticket_handling_rules.md` and `docs/aircover_rebooking_and_refund_rules.md`, enforce the Safety Priority Gate programmatically so `hold_booking`, `issue_refund`, `search_open_homes`, and `message_host` are strictly blocked on safety tickets prior to Trust & Safety hand-off, enforce all five comparable-home tests (including exact `<= 1.20 * nightly_price` and `status == available`) with same/neighbouring Lisbon neighborhood preference ranking, enforce exact `[EUR 0.01, total_paid]` refund bounds with zero goodwill add-ons, and enforce one remedy per stay and the EUR 9,000 incident uplift budget.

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

### Audit Note: Comparing `issue_refund` Against Our Ticket Handling Rules

When auditing the `issue_refund` tool description against **Section 3 (Safety Escalation)** and **Section 6 (Refund Specialist Rules)** of [`docs/ticket_handling_rules.md`](docs/ticket_handling_rules.md):

- **What was checked:**
  1. Refund cap (`EUR 0.01` to exact `total_paid`, never `nightly_price * nights`, and zero goodwill/inconvenience additions).
  2. One remedy per stay (closing the reservation and forbidding refunds on stays already rebooked).
  3. Safety override (forbidding `issue_refund` before live Trust & Safety hand-off even when `guest_requested == "refund"`).
- **What was changed / tightened:**
  - A generic refund description (*"Issue a refund up to the booking price"*) would expose agents to two real Lisbon traps: over-refunding promo-discounted **`LIS-TKT-0028`** (`4 × EUR 120.00 = EUR 480.00` instead of `total_paid = EUR 432.00`), and auto-refunding safety tickets **`LIS-TKT-0007`** (bleeding knee) and **`LIS-TKT-0034`** (followed from metro) simply because those guests asked only for money.
  - We tightened the `issue_refund` FastMCP docstring—and mirrored it programmatically in `BookingStore.issue_refund`—to explicitly name **`exact total_paid`** (honoring promo discounts like `LIS-TKT-0028`), prohibit goodwill add-ons, state the **one-remedy-per-stay** lock, and explicitly forbid calling `issue_refund` on any safety ticket before `handoff_to_safety_agent` even when the guest asks only for a refund.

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

# 4. Run the full automated test suite (18 tests: Stage 1 rules + Stage 2 FastMCP tools)
PYTHONPATH=src python -m unittest discover -s tests -v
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
