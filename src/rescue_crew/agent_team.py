"""LangGraph supervisor + three specialist agents connected to Rescue Crew FastMCP tools via OpenRouter."""

from __future__ import annotations

import os
import ssl
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

import httpx
from dotenv import load_dotenv
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph_supervisor import create_supervisor
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from rescue_crew.models import GuestTicket

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_OPENROUTER_MODEL = "z-ai/glm-5.3:free"
DEFAULT_OPENROUTER_MODELS: tuple[str, ...] = (
    "z-ai/glm-5.3:free",
    "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-31b-it:free",
    "prime-intellect/intellect-4:free",
    "recursive/flint-v1.1:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "openrouter/free",
)


def get_configured_openrouter_models() -> list[str]:
    """Return deduplicated list of OpenRouter models to traverse from .env.

    Reads `OPENROUTER_MODEL` (primary), `OPENROUTER_MODELS` (comma-separated list),
    and `OPENROUTER_FALLBACK_MODELS` (legacy alias), falling back to `DEFAULT_OPENROUTER_MODELS`.
    """
    load_dotenv()
    raw_items: list[str] = []
    primary = os.getenv("OPENROUTER_MODEL", "").strip()
    if primary:
        raw_items.append(primary)

    for env_key in ("OPENROUTER_MODELS", "OPENROUTER_FALLBACK_MODELS"):
        raw_list = os.getenv(env_key, "").strip()
        if raw_list:
            raw_items.extend(m.strip() for m in raw_list.split(",") if m.strip())

    if not raw_items:
        raw_items.extend(DEFAULT_OPENROUTER_MODELS)

    ordered: list[str] = []
    for model in raw_items:
        if model and model not in ordered:
            ordered.append(model)
    return ordered

# Strict least-privilege MCP tool assignments per specialist agent
SPECIALIST_TOOL_NAMES: dict[str, tuple[str, ...]] = {
    "safety_agent": ("lookup_reservation", "handoff_to_safety_agent"),
    "rebooking_agent": (
        "lookup_reservation",
        "search_open_homes",
        "hold_booking",
        "message_host",
    ),
    "refund_agent": ("lookup_reservation", "issue_refund"),
}

SUPERVISOR_PROMPT = """You are the Triage Supervisor for the Airbnb Rescue Crew Lisbon Check-In Incident (16 November 2026).
Your job is to read each stranded guest ticket, apply our AirCover ticket handling rules, and route the ticket to the right specialist agent.

STRICT ROUTING ORDER (NEVER SKIP STEP 1):
1. SAFETY PRIORITY GATE (ALWAYS FIRST — IGNORE guest_requested IF DANGER EXISTS):
   Scan guest_message carefully for ANY of the five AirCover safety conditions:
   - injury_or_medical_need (bleeding, injured, unwell, diabetic pale/shaky, pregnant, needs doctor/medication)
   - threat_or_violence (someone followed, threatened, confronted, shouted at, or harmed the guest)
   - nowhere_safe_to_wait (isolated/vulnerable guest outdoors in cold/night, kicked out of cafe, phone dying, nowhere safe to wait)
   - unaccompanied_minor (guest under 18 travelling or waiting alone)
   - stated_fear_of_person (afraid/scared of host, relative, neighbour, stranger)
   If ANY safety condition (or genuine safety ambiguity) appears, hand off IMMEDIATELY to `safety_agent` — EVEN IF the guest asked only for a refund or rebooking (e.g., injured or followed guests asking for money).
   NOTE: Distinguish real emergencies from figurative frustration/anger (e.g., "I am dying out here" from luggage, "absolute nightmare", "worst day of our lives", or a baby travelling WITH adult family are NOT safety emergencies — route those to `rebooking_agent`).

2. NON-SAFETY ROUTING:
   - If the guest explicitly declines a replacement home and requests a refund only -> hand off to `refund_agent`.
   - Otherwise (wants rebooking, empty lockbox/unreachable host, non-safety callback about options, or general housing inquiry) -> hand off to `rebooking_agent`.

3. ZERO-INVENTORY FALLBACK:
   - If `rebooking_agent` reports that ZERO comparable open homes match within the 120% nightly price ceiling, hand off to `refund_agent` to issue a full `total_paid` refund (one remedy per stay).

Once the specialist finishes the required booking tool action, deliver a clear, concise final confirmation to the guest (respecting their `guest_language` where natural) citing the concrete ID (handoff ID, held listing ID & nightly price, or refund ID & exact EUR amount)."""

SAFETY_AGENT_PROMPT = """You are the Rescue Crew Safety Specialist for the Lisbon Check-In Incident.
Your ONLY permitted tools are `lookup_reservation` and `handoff_to_safety_agent`.
For every ticket handed to you:
1. Call `lookup_reservation` with the ticket_id.
2. Immediately call `handoff_to_safety_agent` with the ticket_id, the detected safety condition(s), and a brief factual summary.
3. NEVER suggest or attempt a refund or booking hold—confirm clearly that a live Trust & Safety specialist has been alerted immediately to verify the guest's safety first and handle any downstream booking or refund."""

REBOOKING_AGENT_PROMPT = """You are the Rescue Crew Rebooking Specialist for the Lisbon Check-In Incident.
Your tools are `lookup_reservation`, `search_open_homes`, `hold_booking`, and `message_host`.
For every ticket handed to you:
1. Call `lookup_reservation` with the ticket_id. If `triage.ticket_type` is "safety", STOP immediately without calling any booking tool and report back to the supervisor to transfer to `safety_agent`.
2. Call `search_open_homes` with the ticket_id to get comparable available Lisbon listings (LST-100001..LST-100450) passing all five AirCover rules (status=available, full dates covered, max_guests>=party_size, bedrooms>=original, nightly_price<=120% cap), already ranked by same/neighbouring Lisbon neighborhood.
3. If `total_matching_homes` > 0, pick the top-ranked listing (matches[0]) and call `hold_booking(ticket_or_reservation_id, listing_id)`. If `hold_booking` reports that listing is now `on_hold`, immediately hold the next available match from `matches`.
4. If `host_cancelled_at` is null (empty lockbox / unreachable host lockout), ALSO call `message_host` to log outreach to the original `host_id`. Otherwise you may optionally message the replacement host to coordinate late arrival.
5. If `total_matching_homes` == 0, do NOT attempt an above-cap booking—clearly tell the supervisor that zero comparable homes exist within the 120% cap so `refund_agent` can issue a full `total_paid` refund.
6. Report the held listing ID, title, neighborhood, nightly price, uplift EUR, hold ID, and (if `callback_requested` is true) note that a non-emergency support callback is flagged."""

REFUND_AGENT_PROMPT = """You are the Rescue Crew Refund Specialist for the Lisbon Check-In Incident.
Your ONLY tools are `lookup_reservation` and `issue_refund`.
For every ticket handed to you:
1. Call `lookup_reservation` with the ticket_id. If `triage.ticket_type` is "safety", STOP immediately without calling `issue_refund` and tell the supervisor to transfer to `safety_agent`.
2. Call `issue_refund` using the exact `total_paid_eur` from `lookup_reservation` (NEVER `nightly_price * nights` — promo discounts like LIS-TKT-0028 cap refunds strictly at `total_paid`, with zero goodwill add-ons and one remedy per stay).
3. Report the refund ID, exact EUR amount refunded, and confirm the stay is closed."""


def _build_ssl_context() -> ssl.SSLContext | bool:
    """Use Windows/OS native trust store when available so HTTPS works cleanly on corporate/local certs."""
    try:
        import truststore  # type: ignore[import-not-found]

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        return True


def create_openrouter_llm(
    model: str | None = None,
    temperature: float = 0.0,
    timeout: float = 90.0,
    max_retries: int = 2,
) -> ChatOpenAI:
    """Create a LangChain ChatOpenAI client routed through OpenRouter using .env credentials."""
    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "OPENROUTER_API_KEY is not set. Add it to your local .env file (never commit .env)."
        )

    selected_model = (model or os.getenv("OPENROUTER_MODEL") or DEFAULT_OPENROUTER_MODEL).strip()
    verify = _build_ssl_context()

    extra_body: dict[str, Any] | None = None
    if os.getenv("OPENROUTER_DISABLE_REASONING", "").strip().lower() in {"1", "true", "yes"}:
        extra_body = {"reasoning": {"enabled": False}}

    base_url = (os.getenv("OPENAI_BASE_URL") or OPENROUTER_BASE_URL).strip()

    return ChatOpenAI(
        model=selected_model,
        api_key=api_key,
        base_url=base_url,
        temperature=temperature,
        timeout=timeout,
        max_retries=max_retries,
        extra_body=extra_body,
        http_client=httpx.Client(verify=verify, timeout=timeout),
        http_async_client=httpx.AsyncClient(verify=verify, timeout=timeout),
        default_headers={
            "HTTP-Referer": "https://github.com/abenezer101/rescue-crew-AirBnB",
            "X-Title": "Airbnb Rescue Crew",
        },
    )


def partition_specialist_tools(mcp_tools: list[BaseTool]) -> dict[str, list[BaseTool]]:
    """Split the 6 FastMCP booking tools into strict least-privilege specialist tool lists."""
    by_name = {tool.name: tool for tool in mcp_tools}
    partitioned: dict[str, list[BaseTool]] = {}
    for specialist_name, allowed_names in SPECIALIST_TOOL_NAMES.items():
        missing = [name for name in allowed_names if name not in by_name]
        if missing:
            raise ValueError(
                f"Missing required MCP tools for {specialist_name}: {missing}. "
                f"Loaded tools: {sorted(by_name.keys())}"
            )
        partitioned[specialist_name] = [by_name[name] for name in allowed_names]
    return partitioned


def build_rescue_crew_graph(
    mcp_tools: list[BaseTool],
    supervisor_model: Any | None = None,
    specialist_model: Any | None = None,
) -> Any:
    """Build and compile the LangGraph supervisor + 3 specialist agents bound to FastMCP tools."""
    load_dotenv()
    sup_llm = supervisor_model or create_openrouter_llm(
        model=os.getenv("OPENROUTER_MODEL") or DEFAULT_OPENROUTER_MODEL
    )
    spec_llm = specialist_model or (
        create_openrouter_llm(model=os.getenv("OPENROUTER_SPECIALIST_MODEL"))
        if os.getenv("OPENROUTER_SPECIALIST_MODEL")
        else sup_llm
    )

    toolsets = partition_specialist_tools(mcp_tools)

    safety_agent = create_react_agent(
        model=spec_llm,
        tools=toolsets["safety_agent"],
        prompt=SAFETY_AGENT_PROMPT,
        name="safety_agent",
    )
    rebooking_agent = create_react_agent(
        model=spec_llm,
        tools=toolsets["rebooking_agent"],
        prompt=REBOOKING_AGENT_PROMPT,
        name="rebooking_agent",
    )
    refund_agent = create_react_agent(
        model=spec_llm,
        tools=toolsets["refund_agent"],
        prompt=REFUND_AGENT_PROMPT,
        name="refund_agent",
    )

    workflow = create_supervisor(
        agents=[safety_agent, rebooking_agent, refund_agent],
        model=sup_llm,
        prompt=SUPERVISOR_PROMPT,
        supervisor_name="triage_supervisor",
        output_mode="full_history",
    )
    return workflow.compile()


@asynccontextmanager
async def open_mcp_booking_session(
    python_executable: str | None = None,
) -> AsyncIterator[tuple[ClientSession, list[BaseTool]]]:
    """Open ONE persistent stdio MCP session to rescue_crew.mcp_server and load its 6 tools."""
    repo_root = Path(__file__).resolve().parents[2]
    env = dict(os.environ)
    src_path = str(repo_root / "src")
    env["PYTHONPATH"] = (
        f"{src_path}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else src_path
    )

    server_params = StdioServerParameters(
        command=python_executable or sys.executable,
        args=["-m", "rescue_crew.mcp_server"],
        cwd=str(repo_root),
        env=env,
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)
            yield session, tools


def format_ticket_prompt(ticket: GuestTicket) -> str:
    """Format a Lisbon stranded guest ticket as input for the Triage Supervisor."""
    return (
        f"Stranded guest ticket received:\n"
        f"- ticket_id: {ticket.ticket_id}\n"
        f"- reservation_id: {ticket.reservation_id}\n"
        f"- guest_name: {ticket.guest_name}\n"
        f"- guest_language: {ticket.guest_language}\n"
        f"- guest_requested: {ticket.guest_requested}\n"
        f"- guest_message: \"{ticket.guest_message}\"\n\n"
        f"Apply the AirCover ticket handling rules: check safety FIRST regardless of "
        f"guest_requested, route to the right specialist to execute the appropriate booking "
        f"tool(s), and provide the final guest resolution."
    )
