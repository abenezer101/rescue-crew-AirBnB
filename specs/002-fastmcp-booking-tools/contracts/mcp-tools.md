# FastMCP Tool Contracts (Six Booking Tools)

**Server Name**: `rescue-crew-booking-tools` (`src/rescue_crew/mcp_server.py`)

| # | Tool Name | Purpose | Policy Guardrails Enforced |
|---|---|---|---|
| 1 | `lookup_reservation` | Look up a stranded guest reservation by `ticket_id` or `reservation_id` from the 60 Lisbon tickets | Returns AirCover qualification, Safety Priority Gate decision (`ticket_type`, `safety_conditions`, `requires_human_handoff`), 120% nightly cap, `total_paid` refund cap, and current remedy state |
| 2 | `search_open_homes` | Search the 450 Lisbon open listings for comparable homes for a reservation | Refuses `safety` tickets; returns ONLY `available` listings (`LST-100001`–`LST-100450`) passing all 5 comparable-home tests (dates, `max_guests`, `bedrooms`, `status`, `<= 120%` nightly rate); ranks same & neighbouring Lisbon neighborhoods first |
| 3 | `hold_booking` | Place a booking hold on a qualifying replacement listing for a reservation | **Forbidden on `safety` tickets**; enforces one remedy per stay; re-checks all 5 comparable-home tests; enforces EUR 9,000 cumulative incident uplift budget; flips listing from `available` to `on_hold` |
| 4 | `issue_refund` | Issue a monetary refund for a reservation and close the stay | **Forbidden on `safety` tickets** prior to Trust & Safety hand-off; enforces one remedy per stay; enforces exact `[EUR 0.01, total_paid]` bounds (no goodwill add-ons; honors promo-code discounts like `LIS-TKT-0028`) |
| 5 | `message_host` | Send a logged message to an original or replacement host | **Blocked on `safety` tickets** before Trust & Safety hand-off (prevents alerting threatening hosts/relatives like `LIS-TKT-0046`); validates host ID and logs outreach |
| 6 | `handoff_to_safety_agent` | Immediately hand off a ticket to a live Trust & Safety specialist | **ONLY permitted action tool on `safety` tickets**; records detected/reported safety conditions and locks the stay against automated `hold_booking` and `issue_refund` |
