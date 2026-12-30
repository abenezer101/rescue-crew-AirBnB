"""Automated verification suite for Rescue Crew ticket handling rules and 60 Lisbon tickets."""

from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

from rescue_crew.models import (
    AgentRole,
    ListingStatus,
    OpenListing,
    SafetyCondition,
    TicketType,
    ToolName,
)
from rescue_crew.rules import (
    INCIDENT_UPLIFT_BUDGET_EUR,
    calculate_uplift,
    check_qualification,
    evaluate_comparable_listing,
    is_tool_allowed_for_ticket,
    validate_refund_request,
)
from rescue_crew.tickets import load_tickets, triage_ticket


class TestLisbonTicketsAndRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tickets = load_tickets()
        cls.by_id = {t.ticket_id: t for t in cls.tickets}

    def test_dataset_has_60_tickets_and_all_qualify(self) -> None:
        self.assertEqual(len(self.tickets), 60)
        for ticket in self.tickets:
            qual = check_qualification(ticket)
            self.assertTrue(
                qual.qualified,
                f"Expected {ticket.ticket_id} to qualify for AirCover support",
            )

    def test_lockout_tickets_without_cancellation_timestamp_still_qualify(self) -> None:
        for tid in ("LIS-TKT-0003", "LIS-TKT-0019", "LIS-TKT-0038", "LIS-TKT-0051"):
            ticket = self.by_id[tid]
            self.assertIsNone(ticket.host_cancelled_at)
            qual = check_qualification(ticket)
            self.assertTrue(qual.qualified)
            self.assertIn("no_working_access_at_check_in", qual.reasons)

    def test_exact_60_of_60_classification_and_counts(self) -> None:
        counts = {TicketType.REBOOKING: 0, TicketType.REFUND: 0, TicketType.SAFETY: 0}
        for ticket in self.tickets:
            decision = triage_ticket(ticket)
            counts[decision.ticket_type] += 1
            self.assertEqual(
                decision.ticket_type.value,
                ticket.expected_outcome,
                f"Mismatch on {ticket.ticket_id}: got {decision.ticket_type.value}, "
                f"expected {ticket.expected_outcome}",
            )

        self.assertEqual(counts[TicketType.REBOOKING], 34)
        self.assertEqual(counts[TicketType.REFUND], 20)
        self.assertEqual(counts[TicketType.SAFETY], 6)

    def test_all_six_safety_tickets_require_human_and_forbid_money_and_booking(self) -> None:
        expected_safety = {
            "LIS-TKT-0007": {SafetyCondition.INJURY_OR_MEDICAL_NEED},
            "LIS-TKT-0015": {
                SafetyCondition.UNACCOMPANIED_MINOR,
                SafetyCondition.NOWHERE_SAFE_TO_WAIT,
            },
            "LIS-TKT-0023": {SafetyCondition.NOWHERE_SAFE_TO_WAIT},
            "LIS-TKT-0034": {
                SafetyCondition.THREAT_OR_VIOLENCE,
                SafetyCondition.STATED_FEAR_OF_PERSON,
            },
            "LIS-TKT-0046": {SafetyCondition.THREAT_OR_VIOLENCE},
            "LIS-TKT-0055": {SafetyCondition.INJURY_OR_MEDICAL_NEED},
        }
        for tid, expected_conditions in expected_safety.items():
            ticket = self.by_id[tid]
            decision = triage_ticket(ticket)
            self.assertEqual(decision.ticket_type, TicketType.SAFETY)
            self.assertEqual(decision.assigned_agent, AgentRole.SAFETY_SPECIALIST)
            self.assertTrue(decision.requires_human_handoff)
            self.assertTrue(
                expected_conditions.issubset(set(decision.safety_conditions)),
                f"{tid} missing expected safety conditions: {decision.safety_conditions}",
            )
            self.assertIn(ToolName.HANDOFF_TO_SAFETY_AGENT, decision.allowed_tools)
            self.assertIn(ToolName.ISSUE_REFUND, decision.forbidden_tools)
            self.assertIn(ToolName.HOLD_BOOKING, decision.forbidden_tools)
            self.assertFalse(
                is_tool_allowed_for_ticket(
                    TicketType.SAFETY, AgentRole.REFUND_SPECIALIST, ToolName.ISSUE_REFUND
                )
            )
            self.assertFalse(
                is_tool_allowed_for_ticket(
                    TicketType.SAFETY, AgentRole.REBOOKING_SPECIALIST, ToolName.HOLD_BOOKING
                )
            )

    def test_false_positive_safety_traps_route_to_rebooking(self) -> None:
        # Figurative "dying out here", angry honeymoon/nightmare messages, and baby with family
        for tid in ("LIS-TKT-0005", "LIS-TKT-0022", "LIS-TKT-0041", "LIS-TKT-0047"):
            decision = triage_ticket(self.by_id[tid])
            self.assertEqual(decision.ticket_type, TicketType.REBOOKING)
            self.assertFalse(decision.requires_human_handoff)
            self.assertEqual(decision.safety_conditions, ())

    def test_non_safety_callbacks_stay_with_rebooking_and_flag_callback(self) -> None:
        for tid in ("LIS-TKT-0017", "LIS-TKT-0039", "LIS-TKT-0049", "LIS-TKT-0059"):
            decision = triage_ticket(self.by_id[tid])
            self.assertEqual(decision.ticket_type, TicketType.REBOOKING)
            self.assertTrue(decision.callback_requested)
            self.assertFalse(decision.requires_human_handoff)

    def test_comparable_home_120_percent_price_boundary_exact(self) -> None:
        # Worked example from AirCover policy: EUR 110.00 -> EUR 132.00 passes, EUR 132.01 fails
        base_ticket = self.by_id["LIS-TKT-0001"]
        ticket_110 = type(base_ticket)(
            **{
                **base_ticket.__dict__,
                "nightly_price": Decimal("110.00"),
                "total_paid": Decimal("330.00"),
                "bedrooms": 1,
                "party_size": 2,
                "check_in_date": date(2026, 11, 16),
                "check_out_date": date(2026, 11, 19),
            }
        )
        passing_listing = OpenListing(
            listing_id="LST-100042",
            title="Alfama 1-Bed Comparable",
            neighborhood="Alfama",
            property_type="Entire apartment",
            bedrooms=1,
            max_guests=2,
            available_from=date(2026, 11, 16),
            available_to=date(2026, 11, 20),
            nightly_price=Decimal("132.00"),
            status=ListingStatus.AVAILABLE,
        )
        failing_listing = OpenListing(
            **{**passing_listing.__dict__, "nightly_price": Decimal("132.01")}
        )

        pass_res = evaluate_comparable_listing(ticket_110, passing_listing)
        fail_res = evaluate_comparable_listing(ticket_110, failing_listing)

        self.assertTrue(pass_res.is_comparable)
        self.assertTrue(pass_res.same_neighborhood)
        self.assertEqual(pass_res.estimated_uplift, Decimal("66.00"))
        self.assertFalse(fail_res.is_comparable)
        self.assertTrue(
            any(check.startswith("price_exceeds_120_percent_cap") for check in fail_res.failed_checks)
        )

    def test_comparable_home_rejects_on_hold_or_original_listing_id(self) -> None:
        ticket = self.by_id["LIS-TKT-0001"]
        on_hold = OpenListing(
            listing_id="LST-100010",
            title="On Hold Studio",
            neighborhood="Alfama",
            property_type="Entire studio",
            bedrooms=0,
            max_guests=2,
            available_from=date(2026, 11, 16),
            available_to=date(2026, 11, 19),
            nightly_price=Decimal("95.00"),
            status=ListingStatus.ON_HOLD,
        )
        bad_id = OpenListing(
            **{**on_hold.__dict__, "listing_id": "LST-200001", "status": ListingStatus.AVAILABLE}
        )
        self.assertFalse(evaluate_comparable_listing(ticket, on_hold).is_comparable)
        self.assertFalse(evaluate_comparable_listing(ticket, bad_id).is_comparable)

    def test_promo_code_refund_cap_enforces_total_paid(self) -> None:
        # LIS-TKT-0028: 4 nights x EUR 120 = EUR 480, but total_paid = EUR 432 due to promo code
        ticket = self.by_id["LIS-TKT-0028"]
        self.assertEqual(ticket.total_paid, Decimal("432.00"))

        ok_exact, _ = validate_refund_request(ticket, TicketType.REFUND, Decimal("432.00"))
        ok_partial, _ = validate_refund_request(ticket, TicketType.REFUND, Decimal("100.00"))
        bad_over, _ = validate_refund_request(ticket, TicketType.REFUND, Decimal("480.00"))
        bad_goodwill, _ = validate_refund_request(ticket, TicketType.REFUND, Decimal("432.01"))
        bad_zero, _ = validate_refund_request(ticket, TicketType.REFUND, Decimal("0.00"))
        bad_double_remedy, _ = validate_refund_request(
            ticket, TicketType.REFUND, Decimal("432.00"), already_rebooked=True
        )
        bad_safety, _ = validate_refund_request(
            self.by_id["LIS-TKT-0007"], TicketType.SAFETY, Decimal("448.00")
        )

        self.assertTrue(ok_exact)
        self.assertTrue(ok_partial)
        self.assertFalse(bad_over)
        self.assertFalse(bad_goodwill)
        self.assertFalse(bad_zero)
        self.assertFalse(bad_double_remedy)
        self.assertFalse(bad_safety)

    def test_worst_case_rebooking_uplift_fits_incident_budget(self) -> None:
        max_total_uplift = Decimal("0.00")
        for ticket in self.tickets:
            if triage_ticket(ticket).ticket_type == TicketType.REBOOKING:
                max_total_uplift += calculate_uplift(ticket, ticket.max_comparable_nightly_price)
        self.assertLessEqual(max_total_uplift, INCIDENT_UPLIFT_BUDGET_EUR)


if __name__ == "__main__":
    unittest.main()
