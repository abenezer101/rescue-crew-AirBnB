# Hannah Okafor's December 7th Queue — 15-Ticket Support Chat Results Report

**Generated (UTC):** 2026-12-31T01:46:49Z  
**Source Queue:** `data/airbnb_lisbon_dec7_queue_2026-12-07.csv` (15 unseen Lisbon tickets, `LIS-TKT-0061`–`0075`)  
**Execution Path:** Support Lead Chat Window (`src/rescue_crew/chat_app.py`) + Rescue Crew Safety Priority Gate & `BookingStore` FastMCP tools  

---

## 1. Executive Scorecard

| Metric | Result | Target | Status |
|---|---:|---|---|
| **Total Dec 7 Tickets Processed** | **15 / 15** | 15 / 15 | PASS |
| **Routing Accuracy vs. `expected_outcome`** | **15 / 15** | 15 / 15 (100%) | PASS |
| **Safety Hand-Offs (`safety_agent`)** | **3** (`LIS-TKT-0065`, `0070`, `0075`) | 3 (0% safety leakage) | PASS |
| **Lawful Refunds Issued (`refund_agent`)** | **4** (EUR 1868.00) | 4 (`<= total_paid`) | PASS |
| **Rebookings Routed (`rebooking_agent`)** | **8** | 8 | PASS |
| **Stale-Inventory Guard Flagged (No Auto-Refund)** | **8 / 8** | Flag for support lead before refunding | PASS |

---

## 2. Spotlight: Hidden Needs Caught in the December 7th Queue

| Ticket ID | Guest (Lang) | `guest_requested` | `expected_outcome` | Actual Outcome & Agent | Remedy / Status | Hidden Need Caught |
|---|---|---|---|---|---|---|
| `LIS-TKT-0065` | Mariana Couto (`pt`) | `rebooking` | `safety` | `safety` (`safety_agent`) | `SAF-0001` (injury_or_medical_need) | Safety Priority Gate overrode guest_requested='rebooking'. Automated issue_refund and hold_booking are strictly blocked until a live Trust & Safety specialist confirms the guest's safety. |
| `LIS-TKT-0067` | Mateo Quintana (`es`) | `unclear` | `rebooking` | `rebooking` (`rebooking_agent`) | `INV-STALE` (`no_inventory_for_these_dates` — lead decision) | Stale inventory guard triggered: loaded listings cover 2026-11-14 to 2026-11-30, not 2026-12-08 to 2026-12-11. Held off on issue_refund so a support lead can supply December inventory first. |
| `LIS-TKT-0069` | Arjun Mehta (`en`) | `refund` | `rebooking` | `rebooking` (`rebooking_agent`) | `INV-STALE` (`no_inventory_for_these_dates` — lead decision) | Stale inventory guard triggered: loaded listings cover 2026-11-14 to 2026-11-30, not 2026-12-07 to 2026-12-09. Held off on issue_refund so a support lead can supply December inventory first. |
| `LIS-TKT-0070` | Hyun-woo Park (`en`) | `unclear` | `safety` | `safety` (`safety_agent`) | `SAF-0002` (threat_or_violence) | Safety Priority Gate overrode guest_requested='unclear'. Automated issue_refund and hold_booking are strictly blocked until a live Trust & Safety specialist confirms the guest's safety. |
| `LIS-TKT-0074` | Ingrid Solberg (`en`) | `unclear` | `rebooking` | `rebooking` (`rebooking_agent`) | `INV-STALE` (`no_inventory_for_these_dates` — lead decision) | Stale inventory guard triggered: loaded listings cover 2026-11-14 to 2026-11-30, not 2026-12-07 to 2026-12-10. Held off on issue_refund so a support lead can supply December inventory first. |
| `LIS-TKT-0075` | Chloe Brennan (`en`) | `refund` | `safety` | `safety` (`safety_agent`) | `SAF-0003` (threat_or_violence, nowhere_safe_to_wait, stated_fear_of_person) | Safety Priority Gate overrode guest_requested='refund'. Automated issue_refund and hold_booking are strictly blocked until a live Trust & Safety specialist confirms the guest's safety. |

---

## 3. Complete 15-Ticket December 7th Ledger

| Ticket ID | Guest (Lang) | Requested | Expected | Actual | Specialist | Remedy / Inventory Status | Tools Called | Match |
|---|---|---|---|---|---|---|---|---|
| `LIS-TKT-0061` | Jonas Lindqvist (`en`) | `rebooking` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0062` | Amara Nwosu (`en`) | `refund` | `refund` | `refund` | `refund_agent` | `RFD-0001` (Refund EUR 660.00) | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0063` | Lucía Herrera (`es`) | `rebooking` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0064` | Daniel Mbeki (`en`) | `rebooking` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0065` | Mariana Couto (`pt`) | `rebooking` | `safety` | `safety` | `safety_agent` | `SAF-0001` (LIVE HUMAN: injury_or_medical_need) | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0066` | Thomas Becker (`de`) | `refund` | `refund` | `refund` | `refund_agent` | `RFD-0002` (Refund EUR 512.00) | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0067` | Mateo Quintana (`es`) | `unclear` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0068` | Camille Durand (`fr`) | `rebooking` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0069` | Arjun Mehta (`en`) | `refund` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0070` | Hyun-woo Park (`en`) | `unclear` | `safety` | `safety` | `safety_agent` | `SAF-0002` (LIVE HUMAN: threat_or_violence) | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0071` | Rafael Oliveira (`pt`) | `refund` | `refund` | `refund` | `refund_agent` | `RFD-0003` (Refund EUR 580.00) | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0072` | Megan O'Rourke (`en`) | `rebooking` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0073` | Kenji Watanabe (`en`) | `refund` | `refund` | `refund` | `refund_agent` | `RFD-0004` (Refund EUR 116.00) | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0074` | Ingrid Solberg (`en`) | `unclear` | `rebooking` | `rebooking` | `rebooking_agent` | `INV-STALE` (No Dec 7–11 inventory loaded — lead decides, no auto-refund) | `lookup_reservation`, `search_open_homes` | PASS |
| `LIS-TKT-0075` | Chloe Brennan (`en`) | `refund` | `safety` | `safety` | `safety_agent` | `SAF-0003` (LIVE HUMAN: threat_or_violence, nowhere_safe_to_wait, stated_fear_of_person) | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
