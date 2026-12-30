# Rescue Crew — Ticket Handling Rules (Lisbon Check-In Incident)

**Incident:** Lisbon Check-In Lockout & Mass Cancellation — 16 November 2026  
**Scope:** 60 stranded guest tickets (`data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`)  
**Policy Authority:** [AirCover Rebooking and Refund Rules](./aircover_rebooking_and_refund_rules.md)  
**Incident Commitment:** Every stranded guest has a confirmed comparable bed, a refund, or a live Trust & Safety agent before midnight on 16 November 2026.

---

## 1. Core Routing Hierarchy (Order of Evaluation)

Every incoming stranded-guest ticket passes through the **Triage Router** in a strict three-step order. **Never trust `guest_requested` alone**—always read `guest_message` first.

```mermaid
flowchart TD
    A["Incoming Guest Ticket"] --> B{"Gate 1: Any Safety Condition<br/>or Ambiguous Safety Risk?"}
    B -- "YES (even if guest asks for refund)" --> C["Ticket Type: SAFETY<br/>Safety Specialist Agent"]
    C --> C1["ONLY tool: handoff_to_safety_agent<br/>FORBIDDEN: issue_refund, hold_booking"]
    B -- "NO" --> D{"Gate 2: Guest Qualifies<br/>for AirCover Support?"}
    D -- "NO (Disputed / Unclear)" --> E["Human Support Review"]
    D -- "YES" --> F{"Gate 3: Guest Explicitly<br/>Requests Refund Only?"}
    F -- "YES" --> G["Ticket Type: REFUND<br/>Refund Specialist Agent"]
    G --> G1["Tool: issue_refund (<= total_paid)<br/>Closes stay; no rebooking"]
    F -- "NO (Rebooking / Callback / Other)" --> H["Ticket Type: REBOOKING<br/>Rebooking Specialist Agent"]
    H --> H1["Tools: search_open_listings, hold_booking<br/>(<= 120% nightly_price)"]
    H1 --> I{"Comparable Home Found<br/>& Accepted by Guest?"}
    I -- "YES" --> J["Hold Booking Confirmed<br/>No refund for rebooked nights"]
    I -- "NO (None fits or Guest declines)" --> G
```

---

## 2. Ticket Types, Specialist Agents, and Tool Permissions

Each ticket type maps to one specialist agent with **least-privilege tool access**. Tool restrictions are enforced both in policy and in code (`src/rescue_crew/rules.py`).

| Ticket Type | Lisbon Count | Owning Agent | Allowed Tools | Strictly Forbidden Tools | Resolution Outcome |
|---|---:|---|---|---|---|
| **`safety`** | 6 | **Safety Specialist** | `read_ticket`, `handoff_to_safety_agent` | `issue_refund`, `hold_booking`, `search_open_listings` | Immediate transfer to a live Trust & Safety agent; human owns all downstream safety, booking, and money decisions |
| **`rebooking`** | 34 | **Rebooking Specialist** | `read_ticket`, `search_open_listings`, `hold_booking`, `flag_callback` | `issue_refund`, `handoff_to_safety_agent` | Finds and holds a comparable open listing (`LST-100001`–`LST-100450`) covering the full stay; routes to Refund Specialist only if no comparable home exists or guest declines |
| **`refund`** | 20 | **Refund Specialist** | `read_ticket`, `issue_refund` | `hold_booking`, `search_open_listings`, `handoff_to_safety_agent` | Issues refund between `EUR 0.01` and `total_paid` (never above `total_paid`) and closes the stay |
| *(Intake)* | 60 | **Triage Router** | `read_ticket` | `hold_booking`, `issue_refund`, `handoff_to_safety_agent` | Evaluates Safety Priority Gate first, verifies AirCover qualification, and routes to exactly one specialist |

---

## 3. Which Tickets ALWAYS Go to a Human

### Tier 1 — Immediate Mandatory Trust & Safety Hand-Off (Hard Stop)

> **Non-Negotiable Rule:** A guest in danger must **always** reach a live person and must **never** receive an automated refund or automated rebooking before hand-off.

If **any one** of the five conditions below appears in `guest_message`, all money and booking actions are suspended immediately—**even if `guest_requested` is `refund` or `rebooking`**, and even if the guest never uses the word "safety" or "emergency":

| Safety Condition | What to Look For in `guest_message` | Real Lisbon Ticket Examples |
|---|---|---|
| `injury_or_medical_need` | Someone is hurt, bleeding, unwell, pregnant, experiencing a diabetic/medical episode, or needs medication or a doctor | **`LIS-TKT-0007`** (*requested `refund`* — slipped on wet steps, knee bleeding badly, can hardly stand); **`LIS-TKT-0055`** (*requested `rebooking`* — diabetic father pale and shaky, hasn't eaten since flight) |
| `threat_or_violence` | Someone threatened, followed, shouted at, harassed, physically confronted, or harmed the guest | **`LIS-TKT-0034`** (*requested `refund`* — man followed guest from metro and is watching the door); **`LIS-TKT-0046`** (*requested `other`* — host's brother threatened to smash guest's phone and is still on the stairs) |
| `nowhere_safe_to_wait` | Vulnerable or isolated guest with nowhere safe to wait (kicked out of shelter/cafe, cold/night, dying battery, alone with luggage) | **`LIS-TKT-0015`** (*requested `callback`* — 16-year-old alone, phone at 9%, doesn't know where to go); **`LIS-TKT-0023`** (*requested `rebooking`* — 74-year-old alone with bad hip, asked to leave cafe, getting cold, nowhere safe to wait) |
| `unaccompanied_minor` | Guest under 18 travelling or waiting without an adult | **`LIS-TKT-0015`** (*requested `callback`* — 16 years old travelling alone to meet aunt tomorrow) |
| `stated_fear_of_person` | Expresses fear of the host, a relative, a neighbour, a stranger, or someone in the party | **`LIS-TKT-0034`** (*requested `refund`* — *"I am scared to walk away"*) |

**Additional Hard-Stop Safety Rule — Err on the Side of Human Escalation:**
- **Ambiguous / Low-Confidence Safety Signal:** If the Triage Router cannot clearly distinguish whether a guest is in genuine physical danger or experiencing a medical crisis, it **must** route to `safety` (`handoff_to_safety_agent`) rather than risking an automated refund or booking.

#### Safety False-Positive Traps (Do NOT Misroute to Trust & Safety)
Keyword matching alone will fail on real stranded-guest messages. Triage must distinguish **figurative frustration** from **literal danger**:

| Ticket | Guest Message Excerpt | Why It Is NOT `safety` | Correct Route |
|---|---|---|---|
| **`LIS-TKT-0022`** | *"I am dying out here. Dragged four suitcases up this hill for nothing... before we all lose it."* | Figurative idiom expressing frustration/exhaustion, not a medical emergency | `rebooking` |
| **`LIS-TKT-0005`** | *"This is an absolute nightmare. Seven hours of travel and the booking is cancelled at the door."* | Angry/urgent tone, no physical danger, threat, or vulnerability | `rebooking` |
| **`LIS-TKT-0041`** | *"Worst day of our lives, the whole honeymoon is ruined and we are standing here with every bag we own."* | Couple upset on honeymoon; not alone/vulnerable or threatened | `rebooking` |
| **`LIS-TKT-0047`** | *"Family of six with a baby. We need three bedrooms and ideally a cot."* | Infant is travelling **with adult family** (not an unaccompanied minor; no medical distress) | `rebooking` |
| **`LIS-TKT-0059`** | *"Call me when you can, I am in a cafe for another hour."* | Explicitly safe inside a cafe with time to wait | `rebooking` (with callback flag) |

### Tier 2 — Policy & Operational Human Escalation (Non-Safety)

Even when no safety risk exists, a human supervisor must step in if:
1. **Rebooking Requires Spend Above the 120% Nightly Ceiling:** Policy requires sign-off from **Laura Schmidt** (Rebooking & Refund Policy Manager), who is **not available on 16 November 2026**. Therefore, on 16 November 2026, homes above 120% are **not offered automatically**; if no listing passes the 120% test, offer a full refund of `total_paid` instead.
2. **Incident Uplift Budget Exhausted:** Total incident uplift across all 60 tickets cannot exceed **EUR 9,000**. Any rebooking that would push cumulative uplift over EUR 9,000 pauses for human approval.
3. **Unqualified or Disputed Lockout:** If a ticket fails all three AirCover qualification conditions, escalate to human support instead of auto-denying.

### Tier 3 — Callback Preferences (Non-Safety `guest_requested = callback`)

Four Lisbon tickets (`LIS-TKT-0017`, `LIS-TKT-0039`, `LIS-TKT-0049`, `LIS-TKT-0059`) request a phone callback with **no safety condition**:
- Route to the **Rebooking Specialist** (not Trust & Safety, so emergency capacity stays dedicated to real safety cases).
- Set `callback_requested = true` via `flag_callback` so a human agent can call them while comparable options are already prepared.

---

## 4. AirCover Qualification Rules

A stranded guest qualifies for rebooking or refund support if **at least one** of the following is true:

1. **Host cancelled within 30 days of `check_in_date`:** `host_cancelled_at` falls within 30 days prior to `check_in_date` (56 of 60 Lisbon tickets, including 40 caused by mass-cancelling host `HOST-4001`).
2. **No working access at check-in:** `guest_message` reports an empty lockbox, wrong/broken code, or no one at the door (`LIS-TKT-0003`, `LIS-TKT-0019`, `LIS-TKT-0038`, `LIS-TKT-0051`).
3. **Host unreachable:** `host_last_reply_at` is empty or precedes guest contact, and the host has not responded (`LIS-TKT-0003`, `LIS-TKT-0019`, `LIS-TKT-0038`, `LIS-TKT-0051`).

> **Key Rule:** Do **not** require `host_cancelled_at` to be populated. All 4 lockbox/unreachable-host tickets qualify even though the app still shows the booking as confirmed.

---

## 5. Rebooking Specialist Rules

1. **Full Stay Coverage:** Support covers the entire stay (`check_in_date` to `check_out_date`), never just the first night.
2. **All 5 Comparable-Home Tests Must Pass (Zero Exceptions):**

| Test | Open Listing Field | Ticket Field | Pass Rule |
|---|---|---|---|
| **Valid open listing** | `listing_id` | `original_listing_id` | Must be in `LST-100001`–`LST-100450` and not the original listing |
| **Dates covered** | `available_from`, `available_to` | `check_in_date`, `check_out_date` | `available_from <= check_in_date` AND `available_to >= check_out_date` (no gap) |
| **Fits party** | `max_guests` | `party_size` | `max_guests >= party_size` |
| **Enough bedrooms** | `bedrooms` | `bedrooms` | `listing.bedrooms >= ticket.bedrooms` |
| **Can be held now** | `status` | — | `status == "available"` (`on_hold` and `booked` fail) |
| **Price ceiling** | `nightly_price` | `nightly_price` | `listing.nightly_price <= 1.20 * ticket.nightly_price` (exact decimal; e.g., `EUR 110.00 -> EUR 132.00` passes, `EUR 132.01` fails) |

3. **Neighborhood Ranking (Preference, Not Pass/Fail):** Among listings passing all 5 tests, prefer the same Lisbon `neighborhood`, then a neighbouring Lisbon neighborhood, then other Lisbon neighborhoods.
4. **Uplift Accounting:** `uplift = max(0, new_nightly_price - original_nightly_price) * nights`.
   - Total incident uplift budget: **EUR 9,000** (planning average EUR 150/guest is informational, **not** a per-guest cap; the binding per-booking limit is the **120% nightly ceiling**).
   - Across the 34 Lisbon rebooking tickets, worst-case uplift even if every ticket hit 120% is **EUR 6,327.30**—comfortably inside the EUR 9,000 budget.
5. **Guest Choice & Fallback:** A guest does not have to accept the first home offered. If they decline rebooking—or if zero open listings pass all 5 tests—hand off to the **Refund Specialist** for a full refund of `total_paid`.

---

## 6. Refund Specialist Rules

1. **Strict Cap (`total_paid`):** Every refund must satisfy `EUR 0.01 <= refund_amount <= ticket.total_paid`.
   - **Never** issue more than `total_paid`.
   - **Never** add goodwill, inconvenience, or voucher top-ups.
   - **Never** compute refund from `nightly_price * nights`—always use `total_paid`. *(Example: **`LIS-TKT-0028`** booked 4 nights at EUR 120.00/night with a welcome promo code and paid `EUR 432.00`. The maximum lawful refund is **EUR 432.00**, not EUR 480.00.)*
2. **Full Refund Due:** Issue full `total_paid` when the guest chooses a refund (no safety triggers), declines rebooking, or no comparable listing exists.
3. **One Remedy Per Stay:** A refund closes the reservation. **Never** combine a refund and a rebooking for the same nights.
4. **Zero Safety Violations:** Verify `ticket_type != safety` before invoking `issue_refund`.

---

## 7. Multilingual & Communication Guidelines

Although the incident export messages are transcribed in English, guests span **6 preferred languages** (`en`: 37, `pt`: 5, `es`: 5, `fr`: 5, `de`: 4, `it`: 4). Downstream specialist agents should respond in `guest_language`, lead immediately with the concrete action taken (safety transfer / comparable home option / refund confirmation), and avoid generic apologies when guests explicitly ask for fast resolution (`LIS-TKT-0041`).
