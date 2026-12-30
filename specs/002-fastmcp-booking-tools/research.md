# Research & Design Decisions: FastMCP Booking Tools Server

**Feature**: `002-fastmcp-booking-tools`  
**Date**: 2026-12-30

## Decision 1: Use `mcp.server.fastmcp.FastMCP` (Official MCP Python SDK)

- **Decision**: Build the FastMCP server using `from mcp.server.fastmcp import FastMCP` from the
  official `mcp` package (`mcp>=1.0.0`).
- **Rationale**: `mcp.server.fastmcp.FastMCP` is cleanly installed and verified in the local
  Python 3.11 environment (whereas the standalone `fastmcp` package in global site-packages hit
  a transitive `opentelemetry` import conflict). It provides standard `@mcp.tool()` decorators,
  JSON-schema generation from type hints, and `mcp.list_tools()` introspection.
- **Alternatives Considered**:
  - *Standalone `fastmcp` package*: Blocked by `docket`/`opentelemetry` version conflict in the
    host Python environment.

## Decision 2: Align `OpenListing` Schema with Real 12-Column Lisbon Export

- **Decision**: Extend `OpenListing` in `src/rescue_crew/models.py` with `host_id`,
  `instant_book: bool`, and `rating: Decimal | None` while giving `property_type` a default of
  `""` so all existing Stage 1 unit tests remain 100% backward-compatible.
- **Rationale**: The real 450-row export has 12 columns (`listing_id`, `host_id`,
  `neighborhood`, `bedrooms`, `max_guests`, `title`, `nightly_price`, `available_from`,
  `available_to`, `status`, `instant_book`, `rating`), with 23 listings having blank `rating`
  values.
- **Alternatives Considered**:
  - *Create a duplicate listing dataclass*: Rejected to avoid diverging validation logic from
    `evaluate_comparable_listing`.

## Decision 3: Geographic Adjacency Ranking for Lisbon Neighborhoods

- **Decision**: Rank comparable listings passing all 5 hard AirCover tests by:
  1. Same Lisbon neighborhood (`tier 0`)
  2. Neighbouring Lisbon neighborhood (`tier 1`, using a fixed Lisbon adjacency map across the
     10 dataset neighborhoods)
  3. Any other Lisbon neighborhood (`tier 2`)
  4. Lowest AirCover uplift (`estimated_uplift`), then highest `rating` (treating missing
     ratings as `0`), then `instant_book` first, then `listing_id`.
- **Rationale**: AirCover policy explicitly states *"Being in the same or a neighbouring Lisbon
  neighborhood is preferred when choosing between homes that pass. It is not a pass or fail
  test."* This ranking directly implements the policy while keeping uplift spend disciplined.
- **Alternatives Considered**:
  - *Hard-filter to same neighborhood only*: Rejected because it violates AirCover policy and
    could miss valid replacements in neighbouring districts.

## Decision 4: Block `message_host` on Safety Tickets Prior to Trust & Safety Hand-Off

- **Decision**: Allow `message_host` for non-safety tickets (e.g., unreachable-host lockouts
  like `LIS-TKT-0003` or coordinating check-in with a replacement host), but block automated
  host messaging on `TicketType.SAFETY` tickets.
- **Rationale**: On safety tickets such as `LIS-TKT-0046` (where the host's brother threatened
  the guest on the stairs), an automated message to the host could escalate danger before a
  live Trust & Safety specialist secures the guest.
- **Alternatives Considered**:
  - *Allow `message_host` unconditionally*: Rejected as a safety hazard on confrontation/threat
    tickets.
