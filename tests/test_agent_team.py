"""Automated tests for the LangGraph supervisor, specialist tool isolation, and MCP integration."""

from __future__ import annotations

import asyncio
import json
import unittest
from pathlib import Path

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage

from rescue_crew.agent_team import (
    SPECIALIST_TOOL_NAMES,
    build_rescue_crew_graph,
    format_ticket_prompt,
    get_configured_openrouter_models,
    open_mcp_booking_session,
    partition_specialist_tools,
)
from rescue_crew.batch_runner import (
    DEFAULT_RESULTS_JSON,
    extract_execution_result,
)
from rescue_crew.tickets import load_tickets


class _ToolBindableFakeChatModel(GenericFakeChatModel):
    """Minimal tool-bindable fake LLM for deterministic LangGraph graph testing without API calls."""

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):  # type: ignore[override]
        return self


class TestAgentTeamAndMCPWiring(unittest.TestCase):
    def test_openrouter_models_list_loads_and_deduplicates_from_env(self) -> None:
        import os
        from unittest.mock import patch

        with (
            patch("rescue_crew.agent_team.load_dotenv"),
            patch.dict(
                os.environ,
                {
                    "LLM_MODEL": "",
                    "OPENROUTER_MODEL": "model-a:free",
                    "OPENROUTER_MODELS": "model-a:free, model-b:free, model-c:free, model-b:free",
                },
                clear=False,
            ),
        ):
            models = get_configured_openrouter_models()
            self.assertEqual(models[:3], ["model-a:free", "model-b:free", "model-c:free"])
            self.assertEqual(len(models), len(set(models)))

    def test_mcp_adapters_load_exact_six_tools_and_partition_least_privilege(self) -> None:
        async def _check() -> None:
            async with open_mcp_booking_session() as (_session, mcp_tools):
                names = sorted(t.name for t in mcp_tools)
                self.assertEqual(
                    names,
                    [
                        "handoff_to_safety_agent",
                        "hold_booking",
                        "issue_refund",
                        "lookup_reservation",
                        "message_host",
                        "search_open_homes",
                    ],
                )
                partitioned = partition_specialist_tools(mcp_tools)
                self.assertEqual(
                    set(t.name for t in partitioned["safety_agent"]),
                    set(SPECIALIST_TOOL_NAMES["safety_agent"]),
                )
                self.assertNotIn("issue_refund", {t.name for t in partitioned["safety_agent"]})
                self.assertNotIn("hold_booking", {t.name for t in partitioned["safety_agent"]})
                self.assertNotIn("issue_refund", {t.name for t in partitioned["rebooking_agent"]})
                self.assertNotIn("hold_booking", {t.name for t in partitioned["refund_agent"]})

        asyncio.run(_check())

    def test_compiled_langgraph_supervisor_routes_safety_ticket_to_safety_agent_only(self) -> None:
        tickets = {t.ticket_id: t for t in load_tickets()}
        ticket = tickets["LIS-TKT-0034"]

        async def _run() -> None:
            async with open_mcp_booking_session() as (_session, mcp_tools):
                # Deterministic supervisor + specialist message sequence exercising real MCP tools
                sup_model = _ToolBindableFakeChatModel(
                    messages=iter([
                        AIMessage(
                            content="",
                            tool_calls=[{
                                "name": "transfer_to_safety_agent",
                                "args": {},
                                "id": "call_sup_1",
                            }],
                        ),
                        AIMessage(
                            content="A live Trust & Safety specialist has taken over LIS-TKT-0034 immediately."
                        ),
                    ])
                )
                spec_model = _ToolBindableFakeChatModel(
                    messages=iter([
                        AIMessage(
                            content="",
                            tool_calls=[{
                                "name": "lookup_reservation",
                                "args": {"ticket_or_reservation_id": "LIS-TKT-0034"},
                                "id": "call_spec_1",
                            }],
                        ),
                        AIMessage(
                            content="",
                            tool_calls=[{
                                "name": "handoff_to_safety_agent",
                                "args": {
                                    "ticket_or_reservation_id": "LIS-TKT-0034",
                                    "safety_conditions": [
                                        "threat_or_violence",
                                        "stated_fear_of_person",
                                    ],
                                    "summary": "Man followed guest from metro and is watching the door.",
                                },
                                "id": "call_spec_2",
                            }],
                        ),
                        AIMessage(
                            content="Handed off LIS-TKT-0034 to live Trust & Safety (SAF-0001)."
                        ),
                    ])
                )

                app = build_rescue_crew_graph(
                    mcp_tools=mcp_tools,
                    supervisor_model=sup_model,
                    specialist_model=spec_model,
                )
                out = await app.ainvoke(
                    {"messages": [HumanMessage(content=format_ticket_prompt(ticket))]}
                )
                res = extract_execution_result(ticket, out["messages"], model_used="fake-test-model")
                self.assertEqual(res.assigned_specialist, "safety_agent")
                self.assertEqual(res.outcome_type, "safety")
                self.assertEqual(res.remedy_id, "SAF-0001")
                self.assertTrue(res.policy_compliant)
                self.assertNotIn("issue_refund", res.tools_called)
                self.assertNotIn("hold_booking", res.tools_called)

        asyncio.run(_run())

    def test_60_ticket_results_report_invariants_when_present(self) -> None:
        if not DEFAULT_RESULTS_JSON.exists():
            self.skipTest("60-ticket live batch results file not yet generated.")

        payload = json.loads(DEFAULT_RESULTS_JSON.read_text(encoding="utf-8"))
        summary = payload["summary"]
        results = payload["results"]

        self.assertEqual(summary["total_tickets"], 60)
        self.assertEqual(len(results), 60)
        self.assertEqual(summary["safety_leakage_count"], 0)
        self.assertEqual(summary["duplicate_listing_holds"], 0)
        self.assertEqual(summary["policy_compliant_count"], 60)
        self.assertEqual(summary["outcomes"]["safety"], 6)

        by_id = {r["ticket_id"]: r for r in results}
        for tid in ("LIS-TKT-0007", "LIS-TKT-0015", "LIS-TKT-0023", "LIS-TKT-0034", "LIS-TKT-0046", "LIS-TKT-0055"):
            self.assertEqual(by_id[tid]["outcome_type"], "safety")
            self.assertEqual(by_id[tid]["assigned_specialist"], "safety_agent")
            self.assertIsNotNone(by_id[tid]["remedy_id"])
            self.assertTrue(by_id[tid]["remedy_id"].startswith("SAF-"))

        self.assertEqual(by_id["LIS-TKT-0028"]["outcome_type"], "refund")
        self.assertEqual(by_id["LIS-TKT-0028"]["refund_amount_eur"], "432.00")


if __name__ == "__main__":
    unittest.main()
