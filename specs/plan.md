# Implementation Plan: Airbnb Rescue Crew

## Overview
Rescue Crew separates **semantic reasoning** (handled by LLM specialist agents in Stage 2) from **deterministic policy enforcement** (built and verified here in Stage 1). Even if an LLM attempts an unsafe action—like refunding a bleeding guest who asked for a refund—the Python tool-guard layer physically blocks it.

---

## Stage 1 — Rules, Ticket Triage & Python Foundation (Completed in This Repo)

1. **Repository & Python Package Setup**
   - `pyproject.toml` configured for Python 3.11+ (`src/rescue_crew/` layout).
   - Canonical Lisbon ticket CSV stored under `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`.
   - Official AirCover ruling preserved under `docs/aircover_rebooking_and_refund_rules.md`.
2. **Domain Models & Policy Engine (`src/rescue_crew/`)**
   - `models.py`: Immutable dataclasses and enums for tickets, listings, safety conditions, agent roles, tools, and triage decisions.
   - `rules.py`: Executable rules for tool-permission isolation, AirCover qualification, comparable-home evaluation, uplift computation, and refund validation.
   - `tickets.py`: Ticket loader, baseline deterministic triage engine, and CLI exporter generating `data/sorted_tickets_summary.csv`.
3. **Human-Readable Rules & Audit Artifacts (`docs/`, `specs/`)**
   - `docs/ticket_handling_rules.md`: Authoritative operational rules for ticket types, specialist tools, and human escalation.
   - `docs/sorted_lisbon_tickets.md`: Complete sorted ledger of all 60 Lisbon tickets.
   - `specs/constitution.md`, `specs/spec.md`, `specs/plan.md`: Spec-driven contract for Stage 2.
4. **Automated Verification (`tests/test_rules_and_tickets.py`)**
   - Validates 60/60 classification accuracy, 60/60 AirCover qualification, hard safety tool-blocking, €132.00 vs €132.01 comparable-home boundary, promo-code refund cap (`LIS-TKT-0028`), and false-positive safety traps (`LIS-TKT-0005`, `0022`, `0041`, `0047`).

---

## Stage 2 — Multi-Agent Execution & Open Listings Integration (Next Stage)

1. **Ingest Open Listings Inventory**
   - Load `airbnb_lisbon_open_listings_2026-11-16.csv` (450 open Lisbon listings, `LST-100001`–`LST-100450`).
   - Build a thread-safe / transactional inventory state manager so two simultaneous rebookings cannot double-hold the same `available` listing.
2. **Wire Specialist Agents with Hard Tool Guards**
   - **Triage Agent (LLM):** Reads `guest_message` semantically to catch nuanced or multilingual safety risks, outputs structured `TriageDecision`, and defers to `safety` whenever confidence is low.
   - **Safety Specialist Agent:** Calls `handoff_to_safety_agent` with structured safety trigger summary and priority level; wrapped so `issue_refund` and `hold_booking` are not even registered in its tool schema.
   - **Rebooking Specialist Agent:** Queries `search_open_listings` filtered strictly through `evaluate_comparable_listing`, ranks same/neighbouring Lisbon neighborhoods first, respects cumulative `EUR 9,000` uplift budget, calls `hold_booking`, and falls back to `Refund Specialist` if zero comparable listings exist or guest declines.
   - **Refund Specialist Agent:** Validates refund through `validate_refund_request`, calls `issue_refund(amount <= total_paid)`, and marks the stay closed.
3. **Evaluation Harness**
   - Replay all 60 Lisbon tickets end-to-end against simulated booking/refund/safety tools.
   - Assert **0% safety leakage** (0 automated refunds/holds on safety tickets), **0% policy violations** (no >120% price holds, no >`total_paid` refunds, no double remedies), and **100% resolution before midnight**.
