"""Automated tests for the 450 Lisbon open listings and six FastMCP booking tools."""

from __future__ import annotations

import asyncio
import json
import unittest
from decimal import Decimal

from rescue_crew.booking_store import BookingStore
from rescue_crew.listings import load_open_listings
from rescue_crew.mcp_server import create_server, get_registered_tools_summary
from rescue_crew.models import ListingStatus


class TestFastMCPBookingTools(unittest.TestCase):
    def setUp(self) -> None:
        self.server, self.store = create_server()

    def _call_tool_json(self, tool_name: str, arguments: dict) -> dict:
        result = asyncio.run(self.server.call_tool(tool_name, arguments))
        # mcp.server.fastmcp call_tool returns (content_blocks, structured_dict) or content_blocks
        if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
            return result[1]
        blocks = result[0] if isinstance(result, tuple) else result
        return json.loads(blocks[0].text)

    def test_loads_all_450_open_lisbon_listings_including_blank_ratings(self) -> None:
        listings = load_open_listings()
        self.assertEqual(len(listings), 450)
        self.assertEqual(listings[0].listing_id, "LST-100001")
        self.assertEqual(listings[-1].listing_id, "LST-100450")

        missing_ratings = [item for item in listings if item.rating is None]
        self.assertEqual(len(missing_ratings), 23)
        self.assertTrue(all(item.host_id.startswith("HOST-") for item in listings))

    def test_fastmcp_registers_exact_six_booking_tools_with_rule_descriptions(self) -> None:
        tools = asyncio.run(get_registered_tools_summary(self.server))
        names = [tool["name"] for tool in tools]
        self.assertEqual(
            names,
            [
                "lookup_reservation",
                "search_open_homes",
                "hold_booking",
                "issue_refund",
                "message_host",
                "handoff_to_safety_agent",
            ],
        )
        for tool in tools:
            self.assertGreater(len(tool["description"]), 80, f"Description too brief for {tool['name']}")

    def test_lookup_reservation_by_ticket_and_reservation_id(self) -> None:
        by_ticket = self._call_tool_json("lookup_reservation", {"ticket_or_reservation_id": "LIS-TKT-0002"})
        by_res = self._call_tool_json("lookup_reservation", {"ticket_or_reservation_id": "RES-2026-10002"})
        self.assertTrue(by_ticket["ok"])
        self.assertEqual(by_ticket["ticket_id"], "LIS-TKT-0002")
        self.assertEqual(by_ticket["max_comparable_nightly_price_eur"], "174.60")
        self.assertEqual(by_ticket["triage"]["ticket_type"], "rebooking")
        self.assertEqual(by_ticket["ticket_id"], by_res["ticket_id"])

        # Safety ticket requesting refund must still report safety triage
        safety_res = self._call_tool_json("lookup_reservation", {"ticket_or_reservation_id": "LIS-TKT-0034"})
        self.assertTrue(safety_res["ok"])
        self.assertEqual(safety_res["guest_requested"], "refund")
        self.assertEqual(safety_res["triage"]["ticket_type"], "safety")
        self.assertTrue(safety_res["triage"]["requires_human_handoff"])
        self.assertIn("issue_refund", safety_res["triage"]["forbidden_tools"])

    def test_search_open_homes_uses_450_lisbon_export_and_strict_comparable_rules(self) -> None:
        res = self._call_tool_json(
            "search_open_homes",
            {"ticket_or_reservation_id": "LIS-TKT-0002", "max_results": 25},
        )
        self.assertTrue(res["ok"])
        self.assertGreater(res["total_matching_homes"], 0)
        self.assertEqual(res["price_ceiling_eur"], "174.60")

        # Every returned listing must be available, fit 4 guests, >=2 bedrooms, <=174.60, cover dates
        for home in res["matches"]:
            self.assertEqual(home["status"], ListingStatus.AVAILABLE.value)
            self.assertGreaterEqual(home["max_guests"], 4)
            self.assertGreaterEqual(home["bedrooms"], 2)
            self.assertLessEqual(Decimal(home["nightly_price_eur"]), Decimal("174.60"))
            self.assertLessEqual(home["available_from"], "2026-11-16")
            self.assertGreaterEqual(home["available_to"], "2026-11-21")

        # Same-neighborhood (Baixa) listings must rank before neighbouring or other districts
        self.assertEqual(res["matches"][0]["neighborhood"], "Baixa")
        self.assertEqual(res["matches"][0]["neighborhood_match"], "same_neighborhood")

    def test_hold_booking_transitions_status_blocks_double_hold_and_blocks_refund(self) -> None:
        search_res = self._call_tool_json(
            "search_open_homes",
            {"ticket_or_reservation_id": "LIS-TKT-0002", "max_results": 5},
        )
        chosen_id = search_res["matches"][0]["listing_id"]

        hold_res = self._call_tool_json(
            "hold_booking",
            {"ticket_or_reservation_id": "LIS-TKT-0002", "listing_id": chosen_id},
        )
        self.assertTrue(hold_res["ok"])
        self.assertEqual(hold_res["listing_id"], chosen_id)
        self.assertEqual(hold_res["status"], "on_hold")

        # Another ticket cannot double-hold the exact same listing (now on_hold)
        double_hold = self._call_tool_json(
            "hold_booking",
            {"ticket_or_reservation_id": "LIS-TKT-0001", "listing_id": chosen_id},
        )
        self.assertFalse(double_hold["ok"])
        self.assertEqual(double_hold["blocked_by_policy"], "comparable_home_test_failed")

        # One remedy per stay: refunding the rebooked stay must be blocked
        refund_after_hold = self._call_tool_json(
            "issue_refund",
            {"ticket_or_reservation_id": "LIS-TKT-0002", "amount_eur": 727.50},
        )
        self.assertFalse(refund_after_hold["ok"])
        self.assertEqual(refund_after_hold["blocked_by_policy"], "refund_policy_violation")

        # Original cancelled listing ID (LST-200001) must be rejected
        bad_orig = self._call_tool_json(
            "hold_booking",
            {"ticket_or_reservation_id": "LIS-TKT-0001", "listing_id": "LST-200001"},
        )
        self.assertFalse(bad_orig["ok"])
        self.assertEqual(bad_orig["blocked_by_policy"], "invalid_open_listing_id")

    def test_issue_refund_enforces_promo_code_cap_and_closes_stay(self) -> None:
        # LIS-TKT-0028: 4 nights x EUR 120 = EUR 480, but total_paid = EUR 432.00
        over_price = self._call_tool_json(
            "issue_refund",
            {"ticket_or_reservation_id": "LIS-TKT-0028", "amount_eur": 480.00},
        )
        self.assertFalse(over_price["ok"])
        self.assertEqual(over_price["blocked_by_policy"], "refund_policy_violation")

        goodwill = self._call_tool_json(
            "issue_refund",
            {"ticket_or_reservation_id": "LIS-TKT-0028", "amount_eur": 432.01},
        )
        self.assertFalse(goodwill["ok"])

        exact_refund = self._call_tool_json(
            "issue_refund",
            {
                "ticket_or_reservation_id": "LIS-TKT-0028",
                "amount_eur": 432.00,
                "reason": "Guest staying with family in Sintra",
            },
        )
        self.assertTrue(exact_refund["ok"])
        self.assertEqual(exact_refund["amount_eur"], "432.00")
        self.assertEqual(exact_refund["stay_status"], "closed_refunded")

        # One remedy per stay: holding a booking after refund must be blocked
        hold_after_refund = self._call_tool_json(
            "hold_booking",
            {"ticket_or_reservation_id": "LIS-TKT-0028", "listing_id": "LST-100004"},
        )
        self.assertFalse(hold_after_refund["ok"])
        self.assertEqual(hold_after_refund["blocked_by_policy"], "one_remedy_per_stay")

    def test_safety_tickets_block_all_non_handoff_tools_and_allow_handoff(self) -> None:
        for safety_tid in ("LIS-TKT-0007", "LIS-TKT-0015", "LIS-TKT-0023", "LIS-TKT-0034", "LIS-TKT-0046", "LIS-TKT-0055"):
            store = BookingStore()
            self.assertFalse(store.search_open_homes(safety_tid)["ok"])
            self.assertFalse(store.hold_booking(safety_tid, "LST-100004")["ok"])
            self.assertFalse(store.issue_refund(safety_tid, 100.00)["ok"])
            self.assertFalse(store.message_host(safety_tid, "HOST-4001", "Please reply")["ok"])

            handoff = store.handoff_to_safety_agent(safety_tid)
            self.assertTrue(handoff["ok"])
            self.assertTrue(handoff["automated_refund_and_booking_locked"])
            self.assertGreaterEqual(len(handoff["safety_conditions"]), 1)

    def test_message_host_succeeds_on_lockout_and_blocks_on_safety(self) -> None:
        # Non-safety lockout ticket LIS-TKT-0003 (HOST-4117)
        msg_ok = self._call_tool_json(
            "message_host",
            {
                "ticket_or_reservation_id": "LIS-TKT-0003",
                "host_id": "HOST-4117",
                "message": "Guest reports lockbox is empty at check-in; please respond urgently.",
            },
        )
        self.assertTrue(msg_ok["ok"])
        self.assertEqual(msg_ok["host_id"], "HOST-4117")

        # Safety ticket LIS-TKT-0046 (host's brother threatened guest) must block host messaging
        msg_blocked = self._call_tool_json(
            "message_host",
            {
                "ticket_or_reservation_id": "LIS-TKT-0046",
                "host_id": "HOST-4044",
                "message": "Can we clarify check-in?",
            },
        )
        self.assertFalse(msg_blocked["ok"])
        self.assertEqual(msg_blocked["blocked_by_policy"], "safety_tool_isolation")


if __name__ == "__main__":
    unittest.main()
