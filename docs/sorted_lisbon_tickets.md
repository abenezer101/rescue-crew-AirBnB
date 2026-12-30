# Sorted Lisbon Stranded Guest Tickets (16 November 2026)

Complete classification of all **60 tickets** from `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv` using the Rescue Crew [Ticket Handling Rules](./ticket_handling_rules.md). Machine-readable output is stored in `data/sorted_tickets_summary.csv`.

## Incident Summary

| Category | Tickets | Owning Agent | Human Escalation | Financial Bounds |
|---|---:|---|---|---|
| **Safety** | **6** | `safety_specialist` | **Immediate mandatory Trust & Safety hand-off** (`handoff_to_safety_agent` only) | All refund & booking tools suspended until human agent decides |
| **Refund** | **20** | `refund_specialist` | Automated (unless disputed/over-cap) | Exact `total_paid` sum across 20 tickets: **EUR 12,020.00** |
| **Rebooking** | **34** | `rebooking_specialist` | Automated (4 non-safety callbacks flagged via `flag_callback`) | Worst-case 20% uplift across all 34 tickets: **EUR 6,327.30** (inside EUR 9,000 budget) |
| **Total** | **60** | — | **6 mandatory immediate hand-offs** + 4 non-safety callback flags | Total `total_paid` across all 60 tickets: **EUR 46,706.50** |

**Notable Data Insights:**
- **40 of 60 tickets (66.7%)** trace back to a single mass-cancelling host (`HOST-4001`).
- **4 of 60 tickets** (`LIS-TKT-0003`, `0019`, `0038`, `0051`) have **no `host_cancelled_at` timestamp** yet qualify under empty lockbox / broken code / unreachable host.
- **1 promo-code refund trap:** `LIS-TKT-0028` (`4 nights × EUR 120.00 = EUR 480.00`, but `total_paid = EUR 432.00`). Refund cap is **EUR 432.00**.
- **6 guest languages:** `en` (37), `pt` (5), `es` (5), `fr` (5), `de` (4), `it` (4).

---

## 1. Safety — Immediate Human Trust & Safety Hand-Off (6 Tickets)

> **Allowed tool:** `handoff_to_safety_agent` ONLY. **`issue_refund` and `hold_booking` are strictly forbidden.**

| Ticket ID | Guest | Lang | `guest_requested` | Safety Trigger(s) | Reason for Immediate Human Hand-Off |
|---|---|---|---|---|---|
| `LIS-TKT-0007` | Chloe Harrington | en | `refund` *(overridden)* | `injury_or_medical_need` | Slipped on wet steps outside the door; knee bleeding badly, can hardly stand. **Must NOT auto-refund despite refund request.** |
| `LIS-TKT-0015` | Freya Lindgren | en | `callback` | `unaccompanied_minor`, `nowhere_safe_to_wait` | 16 years old travelling alone, flat locked, phone battery at 9%, does not know where to go. |
| `LIS-TKT-0023` | Margaret Doyle | en | `rebooking` *(overridden)* | `nowhere_safe_to_wait` | 74 years old, alone with a bad hip, asked to leave cafe, getting cold, nowhere safe to wait. |
| `LIS-TKT-0034` | Natalia Kowalczyk | en | `refund` *(overridden)* | `threat_or_violence`, `stated_fear_of_person` | Followed from metro by a man standing across the street watching the door; afraid to walk away. **Must NOT auto-refund despite refund request.** |
| `LIS-TKT-0046` | Patrick Nolan | en | `other` | `threat_or_violence` | Host's brother confronted guest, threatened to smash phone, and is still on the stairs. |
| `LIS-TKT-0055` | Vikram Mehta | en | `rebooking` *(overridden)* | `injury_or_medical_need` | Diabetic father has gone very pale and shaky and has not eaten since the flight; urgent medical risk. |

---

## 2. Refund — Refund Specialist Agent (20 Tickets)

> **Allowed tool:** `issue_refund` (strictly `EUR 0.01` to `total_paid`, closes stay). **`hold_booking` forbidden.**

| Ticket ID | Guest | Lang | Neighborhood | Nights | Nightly Rate | Max Refund (`total_paid`) | Notes |
|---|---|---|---|---:|---:|---:|---|
| `LIS-TKT-0004` | Beatriz Carvalho | pt | Graca | 2 | EUR 84.00 | EUR 168.00 | Driving back to Porto tonight |
| `LIS-TKT-0008` | Javier Moreno | es | Baixa | 3 | EUR 79.00 | EUR 237.00 | Company booking hotel |
| `LIS-TKT-0011` | Daniel Whitcombe | en | Alcantara | 3 | EUR 99.00 | EUR 297.00 | Staying with friends in Cascais |
| `LIS-TKT-0014` | Hiroshi Tanaka | en | Bairro Alto | 2 | EUR 70.00 | EUR 140.00 | Staying with colleague |
| `LIS-TKT-0018` | Ahmed Siddiqui | en | Alfama | 9 | EUR 142.00 | EUR 1,278.00 | Cutting trip short; requested cash refund, not voucher |
| `LIS-TKT-0021` | Lucia Fernandez | es | Chiado | 2 | EUR 96.00 | EUR 192.00 | Staying with cousin in Almada |
| `LIS-TKT-0025` | Isabella Grant | en | Parque das Nacoes | 3 | EUR 82.00 | EUR 246.00 | Company rebooking hotel for FIL conference |
| `LIS-TKT-0026` | Kenji Watanabe | en | Graca | 8 | EUR 104.00 | EUR 832.00 | Declines risking another host |
| `LIS-TKT-0028` | Ryan Mitchell | en | Chiado | 4 | EUR 120.00 | **EUR 432.00** | **Promo-code trap:** `4 × 120 = 480`, but actual `total_paid` is EUR 432.00 |
| `LIS-TKT-0030` | Joana Ribeiro | pt | Baixa | 3 | EUR 98.00 | EUR 294.00 | Taking last train home to Braga |
| `LIS-TKT-0036` | Grace Turner | en | Graca | 2 | EUR 72.00 | EUR 144.00 | Booking hostel |
| `LIS-TKT-0037` | Felix Hartmann | de | Parque das Nacoes | 9 | EUR 148.00 | EUR 1,332.00 | Staying with colleagues in Oeiras |
| `LIS-TKT-0040` | Marco Ferri | it | Estrela | 3 | EUR 102.00 | EUR 306.00 | Changing plans to Evora |
| `LIS-TKT-0042` | Abigail Ross | en | Bairro Alto | 6 | EUR 158.00 | EUR 948.00 | Booking flight home |
| `LIS-TKT-0044` | Harriet Lowe | en | Belem | 3 | EUR 108.00 | EUR 324.00 | Flying to Madrid |
| `LIS-TKT-0048` | Manon Girard | fr | Baixa | 5 | EUR 116.00 | EUR 580.00 | Found hotel via friend |
| `LIS-TKT-0052` | Oliver Stanton | en | Chiado | 9 | EUR 190.00 | EUR 1,710.00 | Declines rebooking for 9-night stay |
| `LIS-TKT-0053` | Alessandro Greco | it | Belem | 4 | EUR 138.00 | EUR 552.00 | Travelling to Porto instead |
| `LIS-TKT-0056` | Mariana Costa | pt | Baixa | 6 | EUR 140.00 | EUR 840.00 | Driving back to Faro |
| `LIS-TKT-0057` | Jack Thornton | en | Alcantara | 8 | EUR 146.00 | EUR 1,168.00 | Booking hotel independently |

---

## 3. Rebooking — Rebooking Specialist Agent (34 Tickets)

> **Allowed tools:** `search_open_listings`, `hold_booking`, `flag_callback`. **`issue_refund` and `handoff_to_safety_agent` forbidden.**  
> **Fallback rule:** If zero open listings pass all 5 comparable-home tests (or guest declines), hand off to Refund Specialist for full `total_paid`.

| Ticket ID | Guest | Lang | Neighborhood | Party / Beds | Nights | Nightly Rate | 120% Cap / Night | `guest_requested` | Notes & Edge Cases |
|---|---|---|---|---|---:|---:|---:|---|---|
| `LIS-TKT-0001` | Marta Nowak | en | Alfama | 2 / 0 (Studio) | 3 | EUR 92.00 | EUR 110.40 | `rebooking` | Cancelled by `HOST-4001` |
| `LIS-TKT-0002` | Jonas Lindqvist | en | Baixa | 4 / 2 | 5 | EUR 145.50 | EUR 174.60 | `rebooking` | Cancelled by `HOST-4001` |
| `LIS-TKT-0003` | Aisha Rahman | en | Chiado | 2 / 1 | 4 | EUR 138.00 | EUR 165.60 | `rebooking` | **No cancellation timestamp:** empty lockbox + unreachable host |
| `LIS-TKT-0005` | Callum Fraser | en | Bairro Alto | 3 / 2 | 7 | EUR 162.00 | EUR 194.40 | `rebooking` | **Safety trap (angry):** *"absolute nightmare"* — not safety |
| `LIS-TKT-0006` | Lukas Brenner | de | Principe Real | 4 / 2 | 6 | EUR 188.00 | EUR 225.60 | `rebooking` | Family of four |
| `LIS-TKT-0009` | Ruth Abernathy | en | Estrela | 4 / 2 | 8 | EUR 134.00 | EUR 160.80 | `rebooking` | Cancelled by `HOST-4024` |
| `LIS-TKT-0010` | Camille Laurent | fr | Belem | 2 / 1 | 5 | EUR 118.00 | EUR 141.60 | `rebooking` | Cancelled by `HOST-4062` |
| `LIS-TKT-0012` | Giulia Romano | it | Chiado | 3 / 2 | 6 | EUR 176.00 | EUR 211.20 | `rebooking` | Chiado or Baixa |
| `LIS-TKT-0013` | Siobhan Kelly | en | Parque das Nacoes | 6 / 3 | 7 | EUR 214.00 | EUR 256.80 | `rebooking` | Family of 6 with 3 children |
| `LIS-TKT-0016` | Rodrigo Pinto | pt | Graca | 4 / 2 | 5 | EUR 128.00 | EUR 153.60 | `rebooking` | Graca or Alfama |
| `LIS-TKT-0017` | Olivia Brandt | en | Principe Real | 2 / 0 (Studio) | 4 | EUR 121.00 | EUR 145.20 | `callback` | Non-safety callback flagged (`flag_callback`) |
| `LIS-TKT-0019` | Katrin Vogel | de | Estrela | 2 / 1 | 5 | EUR 109.00 | EUR 130.80 | `rebooking` | **No cancellation timestamp:** empty lockbox + no host |
| `LIS-TKT-0020` | Benjamin Hale | en | Baixa | 6 / 3 | 6 | EUR 238.00 | EUR 285.60 | `rebooking` | 6 adults, central Lisbon |
| `LIS-TKT-0022` | Tyler Brooks | en | Belem | 4 / 2 | 7 | EUR 136.00 | EUR 163.20 | `rebooking` | **Safety trap (idiom):** *"I am dying out here"* — figurative exhaustion, not safety |
| `LIS-TKT-0024` | Antoine Mercier | fr | Alcantara | 3 / 2 | 5 | EUR 124.00 | EUR 148.80 | `rebooking` | Water leak cancellation (`HOST-4041`) |
| `LIS-TKT-0027` | Francesca Bianchi | it | Principe Real | 6 / 3 | 5 | EUR 345.00 | EUR 414.00 | `rebooking` | Two families, 3 bedrooms |
| `LIS-TKT-0029` | Emma Johansson | en | Alfama | 4 / 2 | 6 | EUR 152.00 | EUR 182.40 | `other` | Flexible on neighborhood; needs 2 bedrooms |
| `LIS-TKT-0031` | Nathan Cole | en | Estrela | 3 / 2 | 10 | EUR 128.00 | EUR 153.60 | `rebooking` | Longest stay (10 nights); double-booked |
| `LIS-TKT-0032` | Pablo Navarro | es | Bairro Alto | 2 / 0 (Studio) | 5 | EUR 90.00 | EUR 108.00 | `rebooking` | Studio or 1-bed in Bairro Alto / Chiado |
| `LIS-TKT-0033` | Charlotte Evans | en | Belem | 7 / 4 | 6 | EUR 410.00 | EUR 492.00 | `rebooking` | Largest party (7 guests, 4 bedrooms); verify inventory availability |
| `LIS-TKT-0035` | Julien Moreau | fr | Chiado | 4 / 2 | 7 | EUR 196.00 | EUR 235.20 | `rebooking` | 4 adults, 2 bedrooms |
| `LIS-TKT-0038` | Liam O'Connor | en | Alfama | 5 / 3 | 5 | EUR 265.00 | EUR 318.00 | `rebooking` | **No cancellation timestamp:** empty lockbox + host phone off |
| `LIS-TKT-0039` | Sana Qureshi | en | Baixa | 2 / 0 (Studio) | 4 | EUR 86.00 | EUR 103.20 | `callback` | Non-safety callback flagged (`flag_callback`) |
| `LIS-TKT-0041` | Ethan Price | en | Principe Real | 2 / 1 | 7 | EUR 144.00 | EUR 172.80 | `rebooking` | **Safety trap (upset):** *"worst day of our lives... standing here with every bag"* — not safety |
| `LIS-TKT-0043` | Tiago Sousa | pt | Alcantara | 1 / 1 | 4 | EUR 64.00 | EUR 76.80 | `rebooking` | Starting new job tomorrow |
| `LIS-TKT-0045` | Carmen Ortega | es | Chiado | 5 / 3 | 5 | EUR 278.00 | EUR 333.60 | `rebooking` | Prefers lift for grandparents |
| `LIS-TKT-0047` | Victoria Hughes | en | Estrela | 6 / 3 | 8 | EUR 255.00 | EUR 306.00 | `rebooking` | **Safety trap (baby):** Family of 6 with baby (adults present) — not safety |
| `LIS-TKT-0049` | Samuel Adeyemi | en | Parque das Nacoes | 2 / 1 | 4 | EUR 112.00 | EUR 134.40 | `callback` | Non-safety callback flagged (`flag_callback`) |
| `LIS-TKT-0050` | Lily Chen | en | Alfama | 2 / 0 (Studio) | 3 | EUR 94.00 | EUR 112.80 | `rebooking` | Studio or 1-bed in Alfama |
| `LIS-TKT-0051` | Sebastian Krause | de | Bairro Alto | 2 / 1 | 5 | EUR 118.00 | EUR 141.60 | `rebooking` | **No cancellation timestamp:** broken code, empty lockbox, host never replied |
| `LIS-TKT-0054` | Megan Foster | en | Graca | 2 / 1 | 7 | EUR 98.00 | EUR 117.60 | `rebooking` | Graca, Alfama, or Mouraria |
| `LIS-TKT-0058` | Andres Vega | es | Parque das Nacoes | 6 / 3 | 6 | EUR 228.00 | EUR 273.60 | `rebooking` | Has car; flexible on Lisbon area |
| `LIS-TKT-0059` | Rebecca Lindsay | en | Estrela | 1 / 0 (Studio) | 4 | EUR 82.00 | EUR 98.40 | `callback` | Safe inside cafe; non-safety callback flagged (`flag_callback`) |
| `LIS-TKT-0060` | Claire Rousseau | fr | Alfama | 3 / 2 | 5 | EUR 134.00 | EUR 160.80 | `other` | Flexible on neighborhood near metro |
