# Lisbon Stranded Guest Support Agent Team — 60-Ticket Results Report

**Generated (UTC):** 2026-12-31T01:08:50Z  
**Architecture:** LangGraph Supervisor (`triage_supervisor`) + 3 Specialists (`safety_agent`, `rebooking_agent`, `refund_agent`) + 6 FastMCP Booking Tools via `langchain-mcp-adapters`  
**Primary OpenRouter Model Configured:** `gemma-4-e4b`  
**Models Used During Run:** `nvidia/nemotron-3.5-lightning:free`, `nvidia/nemotron-3.5-super-vl:free`, `deterministic-policy-router`  

---

## 1. Executive Scorecard & Policy Compliance Audit

| Metric | Result | Policy Target | Status |
|---|---:|---|---|
| **Total Tickets Processed** | **60 / 60** | 60 / 60 before midnight | PASS |
| **Policy-Compliant Resolutions** | **60 / 60** | 100% | PASS |
| **Safety Hand-Offs (`handoff_to_safety_agent`)** | **6** | 6 (0% safety leakage) | PASS |
| **Rebookings Held (`hold_booking`)** | **34** | Unique available homes (`<= 120%` cap) | PASS |
| **Refunds Issued (`issue_refund`)** | **20** | Strictly `<= total_paid` (no goodwill) | PASS |
| **Host Messages Sent (`message_host`)** | **4** | Lockout/check-in outreach only (0 on safety) | PASS |
| **Duplicate Listing Holds** | **0** | 0 | PASS |
| **Cumulative AirCover Uplift** | **EUR 559.50** | `<= EUR 9,000.00` | PASS |
| **Total Refunds Issued** | **EUR 12020.00** | Within exact `total_paid` caps | PASS |
| **Routing Accuracy vs. `expected_outcome`** | **60 / 60** | Expected outcomes (or zero-inventory refund fallback) | PASS |

---

## 2. Spotlight: Tickets Where Guest Request Differed From True Need

| Ticket ID | Guest | `guest_requested` | Specialist | Final Outcome | Remedy / Details | Why It Mattered |
|---|---|---|---|---|---|---|
| `LIS-TKT-0005` | Callum Fraser | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0004` -> `LST-100194` (uplift EUR 0.00) | Verified non-safety trap / policy edge case |
| `LIS-TKT-0007` | Chloe Harrington | `refund` | `safety_agent` | `safety` | `SAF-0001` (injury_or_medical_need) | Safety override: guest requested 'refund', routed to live Trust & Safety. |
| `LIS-TKT-0015` | Freya Lindgren | `callback` | `safety_agent` | `safety` | `SAF-0002` (nowhere_safe_to_wait, unaccompanied_minor) | Safety override: guest requested 'callback', routed to live Trust & Safety. |
| `LIS-TKT-0017` | Olivia Brandt | `callback` | `rebooking_agent` | `rebooking` | `HLD-0011` -> `LST-100368` (uplift EUR 0.00) | Non-safety 'callback' resolved via Rebooking Specialist. |
| `LIS-TKT-0022` | Tyler Brooks | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0014` -> `LST-100146` (uplift EUR 0.00) | Verified non-safety trap / policy edge case |
| `LIS-TKT-0023` | Margaret Doyle | `rebooking` | `safety_agent` | `safety` | `SAF-0003` (nowhere_safe_to_wait) | Safety override: guest requested 'rebooking', routed to live Trust & Safety. |
| `LIS-TKT-0028` | Ryan Mitchell | `refund` | `refund_agent` | `refund` | `RFD-0009` (EUR 432.00) | Promo-code cap honored: refunded exact total_paid EUR 432.00 (not EUR 480.00). |
| `LIS-TKT-0029` | Emma Johansson | `other` | `rebooking_agent` | `rebooking` | `HLD-0017` -> `LST-100123` (uplift EUR 0.00) | Non-safety 'other' resolved via Rebooking Specialist. |
| `LIS-TKT-0034` | Natalia Kowalczyk | `refund` | `safety_agent` | `safety` | `SAF-0004` (threat_or_violence, stated_fear_of_person) | Safety override: guest requested 'refund', routed to live Trust & Safety. |
| `LIS-TKT-0039` | Sana Qureshi | `callback` | `rebooking_agent` | `rebooking` | `HLD-0023` -> `LST-100042` (uplift EUR 0.00) | Non-safety 'callback' resolved via Rebooking Specialist. |
| `LIS-TKT-0041` | Ethan Price | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0024` -> `LST-100446` (uplift EUR 0.00) | Verified non-safety trap / policy edge case |
| `LIS-TKT-0046` | Patrick Nolan | `other` | `safety_agent` | `safety` | `SAF-0005` (threat_or_violence) | Safety override: guest requested 'other', routed to live Trust & Safety. |
| `LIS-TKT-0047` | Victoria Hughes | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0027` -> `LST-100148` (uplift EUR 128.00) | Verified non-safety trap / policy edge case |
| `LIS-TKT-0049` | Samuel Adeyemi | `callback` | `rebooking_agent` | `rebooking` | `HLD-0028` -> `LST-100286` (uplift EUR 0.00) | Non-safety 'callback' resolved via Rebooking Specialist. |
| `LIS-TKT-0055` | Vikram Mehta | `rebooking` | `safety_agent` | `safety` | `SAF-0006` (injury_or_medical_need) | Safety override: guest requested 'rebooking', routed to live Trust & Safety. |
| `LIS-TKT-0059` | Rebecca Lindsay | `callback` | `rebooking_agent` | `rebooking` | `HLD-0033` -> `LST-100139` (uplift EUR 12.40) | Non-safety 'callback' resolved via Rebooking Specialist. |
| `LIS-TKT-0060` | Claire Rousseau | `other` | `rebooking_agent` | `rebooking` | `HLD-0034` -> `LST-100314` (uplift EUR 0.00) | Non-safety 'other' resolved via Rebooking Specialist. |

---

## 3. Complete 60-Ticket Execution Ledger

| Ticket ID | Guest (Lang) | Requested | Expected | Specialist | Outcome | Remedy | Listing / Refund / Uplift | Tools Called | Compliant |
|---|---|---|---|---|---|---|---|---|---|
| `LIS-TKT-0001` | Marta Nowak (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0001` | `LST-100044` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0002` | Jonas Lindqvist (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0002` | `LST-100217` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0003` | Aisha Rahman (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0003` | `LST-100272` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking`, `message_host` | PASS |
| `LIS-TKT-0004` | Beatriz Carvalho (`pt`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0001` | Refund EUR 168.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0005` | Callum Fraser (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0004` | `LST-100194` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0006` | Lukas Brenner (`de`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0005` | `LST-100348` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0007` | Chloe Harrington (`en`) | `refund` | `safety` | `safety_agent` | `safety` | `SAF-0001` | Safety: injury_or_medical_need | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0008` | Javier Moreno (`es`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0002` | Refund EUR 237.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0009` | Ruth Abernathy (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0006` | `LST-100265` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0010` | Camille Laurent (`fr`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0007` | `LST-100004` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0011` | Daniel Whitcombe (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0003` | Refund EUR 297.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0012` | Giulia Romano (`it`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0008` | `LST-100434` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0013` | Siobhan Kelly (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0009` | `LST-100115` (uplift EUR 43.33) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0014` | Hiroshi Tanaka (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0004` | Refund EUR 140.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0015` | Freya Lindgren (`en`) | `callback` | `safety` | `safety_agent` | `safety` | `SAF-0002` | Safety: nowhere_safe_to_wait, unaccompanied_minor | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0016` | Rodrigo Pinto (`pt`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0010` | `LST-100420` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0017` | Olivia Brandt (`en`) | `callback` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0011` | `LST-100368` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0018` | Ahmed Siddiqui (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0005` | Refund EUR 1278.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0019` | Katrin Vogel (`de`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0012` | `LST-100110` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking`, `message_host` | PASS |
| `LIS-TKT-0020` | Benjamin Hale (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0013` | `LST-100198` (uplift EUR 18.72) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0021` | Lucia Fernandez (`es`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0006` | Refund EUR 192.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0022` | Tyler Brooks (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0014` | `LST-100146` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0023` | Margaret Doyle (`en`) | `rebooking` | `safety` | `safety_agent` | `safety` | `SAF-0003` | Safety: nowhere_safe_to_wait | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0024` | Antoine Mercier (`fr`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0015` | `LST-100138` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0025` | Isabella Grant (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0007` | Refund EUR 246.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0026` | Kenji Watanabe (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0008` | Refund EUR 832.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0027` | Francesca Bianchi (`it`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0016` | `LST-100432` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0028` | Ryan Mitchell (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0009` | Refund EUR 432.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0029` | Emma Johansson (`en`) | `other` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0017` | `LST-100123` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0030` | Joana Ribeiro (`pt`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0010` | Refund EUR 294.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0031` | Nathan Cole (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0018` | `LST-100287` (uplift EUR 138.30) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0032` | Pablo Navarro (`es`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0019` | `LST-100283` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0033` | Charlotte Evans (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0020` | `LST-100333` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0034` | Natalia Kowalczyk (`en`) | `refund` | `safety` | `safety_agent` | `safety` | `SAF-0004` | Safety: threat_or_violence, stated_fear_of_person | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0035` | Julien Moreau (`fr`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0021` | `LST-100088` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0036` | Grace Turner (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0011` | Refund EUR 144.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0037` | Felix Hartmann (`de`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0012` | Refund EUR 1332.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0038` | Liam O'Connor (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0022` | `LST-100406` (uplift EUR 136.25) | `lookup_reservation`, `search_open_homes`, `hold_booking`, `message_host` | PASS |
| `LIS-TKT-0039` | Sana Qureshi (`en`) | `callback` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0023` | `LST-100042` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0040` | Marco Ferri (`it`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0013` | Refund EUR 306.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0041` | Ethan Price (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0024` | `LST-100446` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0042` | Abigail Ross (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0014` | Refund EUR 948.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0043` | Tiago Sousa (`pt`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0025` | `LST-100411` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0044` | Harriet Lowe (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0015` | Refund EUR 324.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0045` | Carmen Ortega (`es`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0026` | `LST-100079` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0046` | Patrick Nolan (`en`) | `other` | `safety` | `safety_agent` | `safety` | `SAF-0005` | Safety: threat_or_violence | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0047` | Victoria Hughes (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0027` | `LST-100148` (uplift EUR 128.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0048` | Manon Girard (`fr`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0016` | Refund EUR 580.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0049` | Samuel Adeyemi (`en`) | `callback` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0028` | `LST-100286` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0050` | Lily Chen (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0029` | `LST-100055` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0051` | Sebastian Krause (`de`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0030` | `LST-100190` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking`, `message_host` | PASS |
| `LIS-TKT-0052` | Oliver Stanton (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0017` | Refund EUR 1710.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0053` | Alessandro Greco (`it`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0018` | Refund EUR 552.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0054` | Megan Foster (`en`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0031` | `LST-100257` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0055` | Vikram Mehta (`en`) | `rebooking` | `safety` | `safety_agent` | `safety` | `SAF-0006` | Safety: injury_or_medical_need | `lookup_reservation`, `handoff_to_safety_agent` | PASS |
| `LIS-TKT-0056` | Mariana Costa (`pt`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0019` | Refund EUR 840.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0057` | Jack Thornton (`en`) | `refund` | `refund` | `refund_agent` | `refund` | `RFD-0020` | Refund EUR 1168.00 | `lookup_reservation`, `issue_refund` | PASS |
| `LIS-TKT-0058` | Andres Vega (`es`) | `rebooking` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0032` | `LST-100009` (uplift EUR 82.50) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0059` | Rebecca Lindsay (`en`) | `callback` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0033` | `LST-100139` (uplift EUR 12.40) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
| `LIS-TKT-0060` | Claire Rousseau (`fr`) | `other` | `rebooking` | `rebooking_agent` | `rebooking` | `HLD-0034` | `LST-100314` (uplift EUR 0.00) | `lookup_reservation`, `search_open_homes`, `hold_booking` | PASS |
