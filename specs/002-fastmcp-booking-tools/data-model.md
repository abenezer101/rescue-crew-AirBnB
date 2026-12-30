# Data Model: FastMCP Booking Tools Server

**Feature**: `002-fastmcp-booking-tools`

## Updated Entity: `OpenListing` (`src/rescue_crew/models.py`)

Maps 1-to-1 with all 12 columns of `data/airbnb_lisbon_open_listings_2026-11-16.csv` (450 rows).

| Field | Type | Constraints / Notes |
|---|---|---|
| `listing_id` | `str` | Required, unique; `LST-100001`..`LST-100450` |
| `host_id` | `str` | Required in CSV (`HOST-NNNN`); default `""` for backward compatibility |
| `neighborhood` | `str` | One of the 10 Lisbon neighborhoods |
| `bedrooms` | `int` | Required, `>= 0` |
| `max_guests` | `int` | Required, `>= 1` |
| `title` | `str` | Required, non-empty |
| `nightly_price` | `Decimal` | Required, quantized to `0.01` EUR |
| `available_from` | `date` | Required ISO date |
| `available_to` | `date` | Required ISO date (`>= available_from`) |
| `status` | `ListingStatus` | `available` (314), `on_hold` (104), or `booked` (32) in initial export |
| `instant_book` | `bool` | Parsed from `"True"` / `"False"` |
| `rating` | `Decimal \| None` | Optional (blank in 23 of 450 rows); quantized to 2 decimals when present |
| `property_type` | `str` | Optional legacy field, default `""` |

## New Ledger Records (`src/rescue_crew/booking_store.py`)

- **`BookingHoldRecord`**: `hold_id`, `ticket_id`, `reservation_id`, `listing_id`, `host_id`,
  `check_in_date`, `check_out_date`, `nights`, `original_nightly_price`, `new_nightly_price`,
  `uplift_eur`, `created_at`
- **`RefundRecord`**: `refund_id`, `ticket_id`, `reservation_id`, `amount_eur`, `total_paid_cap`,
  `reason`, `created_at`
- **`HostMessageRecord`**: `message_id`, `ticket_id`, `reservation_id`, `host_id`, `message`,
  `sent_at`
- **`SafetyHandoffRecord`**: `handoff_id`, `ticket_id`, `reservation_id`, `safety_conditions`,
  `summary`, `guest_language`, `escalated_at`
