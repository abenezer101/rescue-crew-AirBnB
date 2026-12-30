"""FastMCP booking tools server for the Airbnb Rescue Crew stranded guest support team."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from rescue_crew.booking_store import BookingStore
from rescue_crew.listings import DEFAULT_LISTINGS_CSV
from rescue_crew.tickets import DEFAULT_TICKETS_CSV


def create_server(
    tickets_csv: Path = DEFAULT_TICKETS_CSV,
    listings_csv: Path = DEFAULT_LISTINGS_CSV,
) -> tuple[FastMCP, BookingStore]:
    """Create the Rescue Crew FastMCP server with six AirCover-grounded booking tools."""
    store = BookingStore(tickets_csv=tickets_csv, listings_csv=listings_csv)
    mcp = FastMCP(
        name="rescue-crew-booking-tools",
        instructions=(
            "Booking and safety tools for the Airbnb Rescue Crew Lisbon Check-In Incident "
            "(16 November 2026). Always call lookup_reservation first. If any of the five "
            "AirCover safety conditions appears in guest_message, call handoff_to_safety_agent "
            "only—never call issue_refund, hold_booking, search_open_homes, or message_host."
        ),
    )

    @mcp.tool()
    def lookup_reservation(ticket_or_reservation_id: str) -> dict[str, Any]:
        """Look up a stranded guest's reservation and AirCover triage status from the 60 Lisbon tickets.

        Use this tool first on every ticket (by ticket_id like LIS-TKT-0001 or reservation_id like
        RES-2026-10001). Returns full stay dates, party size, bedrooms, original neighborhood,
        120% comparable-home nightly price ceiling, exact total_paid refund cap (honoring promo
        codes), AirCover qualification status (host cancelled within 30 days, no working check-in
        access, or unreachable host), and the Safety Priority Gate triage result. Never trust
        guest_requested alone when safety_conditions is non-empty.
        """
        return store.lookup_reservation(ticket_or_reservation_id)

    @mcp.tool()
    def search_open_homes(
        ticket_or_reservation_id: str,
        max_results: int = 10,
    ) -> dict[str, Any]:
        """Search the 450 open Lisbon listings for comparable replacement homes under AirCover rules.

        Queries the 16 November 2026 Lisbon Open Listings Export (LST-100001 to LST-100450) and
        returns only homes that pass every mandatory comparable-home test: status is available
        (never on_hold or booked), uninterrupted dates covering check_in_date through
        check_out_date, max_guests >= party_size, bedrooms >= original bedrooms, and nightly_price
        <= 1.20 * original nightly_price (no above-120% offers on 16 Nov 2026). Ranks same and
        neighbouring Lisbon neighborhoods first as a preference, not a pass/fail filter. Refused on
        safety tickets; if zero homes match, fall back to issue_refund for full total_paid.
        """
        return store.search_open_homes(ticket_or_reservation_id, max_results=max_results)

    @mcp.tool()
    def hold_booking(
        ticket_or_reservation_id: str,
        listing_id: str,
    ) -> dict[str, Any]:
        """Place a booking hold on a qualifying replacement Lisbon home for the guest's full stay.

        Transitions a comparable open listing (LST-100001 to LST-100450) from available to on_hold
        for check_in_date through check_out_date while tracking uplift against the EUR 9,000
        incident budget. Strictly forbidden on any safety ticket prior to Trust & Safety hand-off,
        forbidden on original cancelled listing IDs (LST-200001 to LST-200060), and enforces one
        remedy per stay (cannot combine a rebooking hold with a refund for the same nights).
        """
        return store.hold_booking(ticket_or_reservation_id, listing_id)

    @mcp.tool()
    def issue_refund(
        ticket_or_reservation_id: str,
        amount_eur: float,
        reason: str = "Guest declined rebooking or no comparable home available",
    ) -> dict[str, Any]:
        """Issue an AirCover refund (EUR 0.01 up to exact total_paid) and close the stay.

        Use only for non-safety guests who decline rebooking or have no comparable home available.
        Strictly forbidden on any safety ticket before live Trust & Safety hand-off—even when the
        guest explicitly asks only for a refund (e.g., LIS-TKT-0007 or LIS-TKT-0034). Never exceeds
        the ticket's exact total_paid (honoring promo discounts like LIS-TKT-0028, with zero
        goodwill or inconvenience add-ons) and enforces one remedy per stay (blocked if already
        rebooked).
        """
        return store.issue_refund(ticket_or_reservation_id, amount_eur=amount_eur, reason=reason)

    @mcp.tool()
    def message_host(
        ticket_or_reservation_id: str,
        host_id: str,
        message: str,
    ) -> dict[str, Any]:
        """Send and log a message to a Lisbon host for check-in lockout follow-up or rebooking.

        Use on non-safety tickets to contact an unreachable original host (e.g., empty lockbox
        tickets LIS-TKT-0003, 0019, 0038, 0051) or to coordinate arrival with a replacement
        listing's host. Blocked on safety tickets prior to Trust & Safety hand-off so automated
        outreach never alerts or escalates a threatening host or relative (e.g., LIS-TKT-0046).
        """
        return store.message_host(ticket_or_reservation_id, host_id=host_id, message=message)

    @mcp.tool()
    def handoff_to_safety_agent(
        ticket_or_reservation_id: str,
        safety_conditions: list[str] | None = None,
        summary: str = "",
    ) -> dict[str, Any]:
        """Immediately escalate a stranded guest ticket to a live Trust & Safety human specialist.

        This is the ONLY permitted action tool whenever any of the five AirCover safety conditions
        (injury_or_medical_need, threat_or_violence, nowhere_safe_to_wait, unaccompanied_minor,
        stated_fear_of_person) or an ambiguous safety risk appears in guest_message—even if the
        guest selected refund or rebooking. Suspends and locks all automated refunds and booking
        holds so the live safety agent confirms the guest's safety first and decides any remedy.
        """
        return store.handoff_to_safety_agent(
            ticket_or_reservation_id,
            safety_conditions=safety_conditions,
            summary=summary,
        )

    return mcp, store


mcp, default_store = create_server()


async def get_registered_tools_summary(server: FastMCP | None = None) -> list[dict[str, Any]]:
    """Return structured metadata for all registered FastMCP tools."""
    target = server or mcp
    tools = await target.list_tools()
    return [
        {
            "name": tool.name,
            "description": (tool.description or "").strip(),
            "parameters": list((tool.inputSchema or {}).get("properties", {}).keys()),
            "required": list((tool.inputSchema or {}).get("required", [])),
        }
        for tool in tools
    ]


def format_tool_list(tools: list[dict[str, Any]]) -> str:
    """Format the registered FastMCP tools for readable CLI output and README documentation."""
    lines = [f"Rescue Crew FastMCP Server — Registered Booking Tools ({len(tools)}):", ""]
    for idx, tool in enumerate(tools, start=1):
        params = ", ".join(tool["parameters"])
        first_line = tool["description"].splitlines()[0] if tool["description"] else ""
        lines.append(f"{idx}. {tool['name']}({params})")
        lines.append(f"   {first_line}")
    return "\n".join(lines)


def main() -> None:
    """CLI entrypoint: print registered tools (--list-tools) or run FastMCP over stdio."""
    parser = argparse.ArgumentParser(
        description="Airbnb Rescue Crew FastMCP Booking Tools Server"
    )
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="Print all registered FastMCP booking tools and exit.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output tool metadata as JSON (used with --list-tools).",
    )
    args = parser.parse_args()

    if args.list_tools:
        tools = asyncio.run(get_registered_tools_summary(mcp))
        if args.json:
            print(json.dumps(tools, indent=2))
        else:
            print(format_tool_list(tools))
        return

    mcp.run()


if __name__ == "__main__":
    main()
