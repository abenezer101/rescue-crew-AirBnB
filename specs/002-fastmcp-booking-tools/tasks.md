---

description: "Actionable, dependency-ordered task list for FastMCP Booking Tools Server"
---

# Tasks: FastMCP Booking Tools Server

**Input**: Design documents from `/specs/002-fastmcp-booking-tools/`  
**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/mcp-tools.md](./contracts/mcp-tools.md), [quickstart.md](./quickstart.md)

---

## Phase 1: Setup & Data Ingestion

- [ ] T001 Place the 450-row, 12-column Lisbon Open Listings Export at `data/airbnb_lisbon_open_listings_2026-11-16.csv`
- [ ] T002 Declare `mcp>=1.0.0` dependency and `rescue-crew-mcp` CLI entrypoint in `pyproject.toml`

## Phase 2: Foundational Models, Adjacency Rules & Listings Loader

- [ ] T003 Update `OpenListing` dataclass and `ToolName.MESSAGE_HOST` per `data-model.md` (`OpenListing.listing_id`, `OpenListing.host_id`, `OpenListing.neighborhood`, `OpenListing.bedrooms`, `OpenListing.max_guests`, `OpenListing.title`, `OpenListing.nightly_price`, `OpenListing.available_from`, `OpenListing.available_to`, `OpenListing.status`, `OpenListing.instant_book`, `OpenListing.rating`) in `src/rescue_crew/models.py`
- [ ] T004 [P] Add Lisbon neighborhood adjacency map (`LISBON_NEIGHBORING_DISTRICTS`, `neighborhood_distance_tier`) and `MESSAGE_HOST` safety-isolation rule in `src/rescue_crew/rules.py`
- [ ] T005 [P] Implement 450-row open listings CSV loader and neighborhood-ranked comparable home search in `src/rescue_crew/listings.py`

## Phase 3: User Story 1 - Reservation Lookup & Safety-First Hand-Off (Priority: P1) 🎯 MVP

- [ ] T006 [US1] Implement `BookingStore.lookup_reservation` and `BookingStore.handoff_to_safety_agent` with safety-lock enforcement per `data-model.md` (`SafetyHandoffRecord`) and `contracts/mcp-tools.md` in `src/rescue_crew/booking_store.py`
- [ ] T007 [US1] Register `lookup_reservation` and `handoff_to_safety_agent` FastMCP tools with plain rule-grounded descriptions in `src/rescue_crew/mcp_server.py`
- [ ] T008 [P] [US1] Add unit tests verifying reservation lookup, safety hand-off, and blocked refunds/holds on safety tickets (`LIS-TKT-0007`, `0034`) in `tests/test_mcp_booking_tools.py`

## Phase 4: User Story 2 - Comparable Open-Home Search & Booking Hold (Priority: P2)

- [ ] T009 [US2] Implement `BookingStore.search_open_homes` and `BookingStore.hold_booking` enforcing all 5 comparable-home tests, `available` -> `on_hold` state transition, EUR 9,000 uplift budget, and single-remedy lock per `data-model.md` (`BookingHoldRecord`) in `src/rescue_crew/booking_store.py`
- [ ] T010 [US2] Register `search_open_homes` and `hold_booking` FastMCP tools with plain rule-grounded descriptions in `src/rescue_crew/mcp_server.py`
- [ ] T011 [P] [US2] Add unit tests verifying 450-listing search accuracy, neighborhood preference ranking, double-hold blocking, and 120% price cap enforcement in `tests/test_mcp_booking_tools.py`

## Phase 5: User Story 3 - Lawful Refund Issuance & Host Messaging (Priority: P3)

- [ ] T012 [US3] Implement `BookingStore.issue_refund` and `BookingStore.message_host` enforcing `[EUR 0.01, total_paid]` promo-code caps, single-remedy lock, and safety-ticket blocking per `data-model.md` (`RefundRecord`, `HostMessageRecord`) in `src/rescue_crew/booking_store.py`
- [ ] T013 [US3] Register `issue_refund` and `message_host` FastMCP tools with plain rule-grounded descriptions in `src/rescue_crew/mcp_server.py`
- [ ] T014 [P] [US3] Add unit tests verifying `LIS-TKT-0028` promo-code cap, single-remedy lock, lockout host messaging (`LIS-TKT-0003`), and blocked safety host messaging (`LIS-TKT-0046`) in `tests/test_mcp_booking_tools.py`

## Phase 6: Polish, Tool Introspection & README Documentation

- [ ] T015 Add `--list-tools` introspection CLI mode to `src/rescue_crew/mcp_server.py` and export new symbols in `src/rescue_crew/__init__.py`
- [ ] T016 Update `README.md` with the key agent instruction excerpt, the exact printed 6-tool FastMCP list, and a note comparing one tool description against `docs/ticket_handling_rules.md`
- [ ] T017 Run full test suite (`tests/test_rules_and_tickets.py` + `tests/test_mcp_booking_tools.py`) and `quickstart.md` validation, then commit and push to GitHub
