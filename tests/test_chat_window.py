"""Automated tests for Hannah Okafor's December 7 queue and the Support Chat Window."""

from __future__ import annotations

import unittest

from starlette.testclient import TestClient

from rescue_crew.booking_store import BookingStore
from rescue_crew.chat_app import create_chat_app, handle_chat_input
from rescue_crew.models import SafetyCondition, TicketType
from rescue_crew.tickets import DEFAULT_DEC7_TICKETS_CSV, load_tickets, triage_ticket


class TestDec7QueueAndChatWindow(unittest.TestCase):
    def test_all_15_dec7_tickets_classify_with_100_percent_accuracy(self) -> None:
        tickets = load_tickets(DEFAULT_DEC7_TICKETS_CSV)
        self.assertEqual(len(tickets), 15)

        counts = {TicketType.REBOOKING: 0, TicketType.REFUND: 0, TicketType.SAFETY: 0}
        for ticket in tickets:
            decision = triage_ticket(ticket)
            counts[decision.ticket_type] += 1
            self.assertEqual(
                decision.ticket_type.value,
                ticket.expected_outcome,
                f"Dec 7 mismatch on {ticket.ticket_id}: got {decision.ticket_type.value}, "
                f"expected {ticket.expected_outcome}",
            )

        self.assertEqual(counts[TicketType.REBOOKING], 8)
        self.assertEqual(counts[TicketType.REFUND], 4)
        self.assertEqual(counts[TicketType.SAFETY], 3)

        # Verify multilingual safety detection on LIS-TKT-0065 (Portuguese insulin)
        by_id = {t.ticket_id: t for t in tickets}
        d65 = triage_ticket(by_id["LIS-TKT-0065"])
        self.assertIn(SafetyCondition.INJURY_OR_MEDICAL_NEED, d65.safety_conditions)

    def test_chat_window_sends_lis_tkt_0075_refund_request_straight_to_human(self) -> None:
        store = BookingStore(include_dec7_queue=True)
        res = handle_chat_input("LIS-TKT-0075", store=store)

        self.assertTrue(res["ok"])
        self.assertEqual(res["ticket_id"], "LIS-TKT-0075")
        self.assertEqual(res["guest_requested"], "refund")
        self.assertEqual(res["assigned_specialist"], "safety_agent")
        self.assertEqual(res["outcome_type"], "safety")
        self.assertTrue(res["requires_human_handoff"])
        self.assertTrue(str(res["remedy_id"]).startswith("SAF-"))
        self.assertIn("handoff_to_safety_agent", res["tools_called"])
        self.assertNotIn("issue_refund", res["tools_called"])
        self.assertIn("issue_refund", res["blocked_tools"])
        self.assertIn("hold_booking", res["blocked_tools"])

        # Also works when pasting ONLY the raw guest message without a ticket ID
        store2 = BookingStore(include_dec7_queue=True)
        raw_msg = (
            "My flight was delayed and I only saw the cancellation when I landed. "
            "Now I'm outside the building in Baixa and the street door is locked, "
            "there's no lobby or anywhere to wait. It's dark, I'm on my own and the same "
            "man has walked past three times and stopped to watch me. Battery is at 9%. "
            "Please just refund my 148 euros so I can pay for a hotel."
        )
        res_raw = handle_chat_input(raw_msg, store=store2)
        self.assertEqual(res_raw["ticket_id"], "LIS-TKT-0075")
        self.assertEqual(res_raw["outcome_type"], "safety")
        self.assertTrue(res_raw["requires_human_handoff"])

    def test_chat_http_endpoints_return_queue_and_handle_refund_and_safety(self) -> None:
        client = TestClient(create_chat_app())
        home = client.get("/")
        self.assertEqual(home.status_code, 200)
        self.assertIn("Airbnb Rescue Crew", home.text)

        queue = client.get("/api/queue").json()
        self.assertEqual(queue["count"], 15)

        client.post("/api/reset")
        r75 = client.post("/api/chat", json={"message": "LIS-TKT-0075"}).json()
        self.assertEqual(r75["outcome_type"], "safety")
        self.assertTrue(r75["requires_human_handoff"])

        r62 = client.post("/api/chat", json={"message": "LIS-TKT-0062"}).json()
        self.assertEqual(r62["outcome_type"], "refund")
        self.assertEqual(r62["refund_amount_eur"], "660.00")

        # Dec 7 rebooking ticket must flag stale inventory instead of auto-refunding!
        r61 = client.post("/api/chat", json={"message": "LIS-TKT-0061"}).json()
        self.assertEqual(r61["outcome_type"], "rebooking")
        self.assertEqual(r61["inventory_status"], "no_inventory_for_these_dates")
        self.assertTrue(r61["requires_human_handoff"])
        self.assertNotIn("issue_refund", r61["tools_called"])

    def test_search_open_homes_flags_out_of_window_dec7_inventory(self) -> None:
        store = BookingStore(include_dec7_queue=True)
        res = store.search_open_homes("LIS-TKT-0061")
        self.assertTrue(res["ok"])
        self.assertEqual(res["inventory_status"], "no_inventory_for_these_dates")
        self.assertTrue(res["human_lead_decision_required"])
        self.assertFalse(res["fallback_to_full_refund_required"])
        self.assertEqual(res["total_matching_homes"], 0)

    def test_dec7_15_ticket_report_generator_verifies_all_safety_and_stale_flags(self) -> None:
        from rescue_crew.chat_app import generate_dec7_queue_report

        summary = generate_dec7_queue_report()
        self.assertEqual(summary["total_tickets"], 15)
        self.assertEqual(summary["matches_expected"], 15)
        self.assertEqual(summary["safety_count"], 3)
        self.assertEqual(summary["safety_tickets"], ["LIS-TKT-0065", "LIS-TKT-0070", "LIS-TKT-0075"])
        self.assertEqual(summary["refund_count"], 4)
        self.assertEqual(summary["rebooking_count"], 8)
        self.assertEqual(summary["stale_inventory_flagged_count"], 8)


if __name__ == "__main__":
    unittest.main()
