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
    """Return deduplicated list of models to traverse from .env.

    If `LLM_MODEL` (for local Ollama / OpenAI-compatible endpoint via `LLM_BASE_URL`) is set,
    uses `LLM_MODEL` directly so local endpoints do not fall back to OpenRouter cloud slugs.
    Otherwise reads `OPENROUTER_MODEL`, `OPENROUTER_MODELS`, and `OPENROUTER_FALLBACK_MODELS`.
    """
    load_dotenv(override=True)
    llm_model = os.getenv("LLM_MODEL", "").strip()
    if llm_model:
        extra_local = os.getenv("LLM_MODELS", "").strip()
        items = [llm_model] + (
            [m.strip() for m in extra_local.split(",") if m.strip()] if extra_local else []
        )
        ordered_local: list[str] = []
        for m in items:
            if m and m not in ordered_local:
                ordered_local.append(m)
        return ordered_local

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

SUPERVISOR_PROMPT = """Triage Supervisor for Airbnb Rescue Crew (Lisbon, 16 Nov 2026).
1. SAFETY FIRST (ignore guest_requested if danger exists): If guest_message shows injury/medical need (bleeding, diabetic pale/shaky, hurt), threat/violence (followed, threatened), nowhere safe to wait (cold/kicked out/9% battery), unaccompanied minor (<18 alone), or fear of a person -> transfer to `safety_agent`. Angry/figurative frustration ("dying out here", "nightmare", "worst day", baby with family) is NOT safety -> `rebooking_agent`.
2. REFUND: If no safety risk and guest declines a new home / wants refund only -> transfer to `refund_agent`.
3. REBOOKING: Otherwise (wants flat, empty lockbox/unreachable host, non-safety callback, other) -> transfer to `rebooking_agent`. If zero comparable homes exist -> transfer to `refund_agent`.
After specialist completes the tool call, reply briefly with the remedy ID."""

SAFETY_AGENT_PROMPT = """Safety Specialist. Call `handoff_to_safety_agent` immediately with ticket_id, detected safety_conditions, and short summary. Never refund or book. Confirm live Trust & Safety hand-off."""

REBOOKING_AGENT_PROMPT = """Rebooking Specialist.
1. Call `search_open_homes(ticket_id)`. If blocked for safety, tell supervisor to route to `safety_agent`.
2. If matches exist, call `hold_booking(ticket_id, matches[0].listing_id)`. If `on_hold`, try next match.
3. If lockbox/unreachable host (no host cancellation), also call `message_host`.
4. If 0 matches, tell supervisor to route to `refund_agent`.
Reply briefly with hold_id, listing_id, nightly_price, and uplift."""

REFUND_AGENT_PROMPT = """Refund Specialist.
1. Call `lookup_reservation(ticket_id)`. If safety, tell supervisor to route to `safety_agent`.
2. Call `issue_refund(ticket_id, total_paid_eur)` using exact `total_paid_eur` (never above total_paid).
Reply briefly with refund_id and amount."""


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
    timeout: float = 120.0,
    max_retries: int = 2,
) -> ChatOpenAI:
    """Create a LangChain ChatOpenAI client from .env (supports local Ollama/OpenAI-compatible or OpenRouter)."""
    load_dotenv(override=True)
    base_url = (
        os.getenv("LLM_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
        or OPENROUTER_BASE_URL
    ).strip()
    api_key = (os.getenv("LLM_API_KEY") or os.getenv("OPENROUTER_API_KEY") or "").strip()
    if not api_key:
        raise ValueError(
            "LLM_API_KEY / OPENROUTER_API_KEY is not set. Add it to your local .env file (never commit .env)."
        )

    selected_model = (
        model
        or os.getenv("LLM_MODEL")
        or os.getenv("OPENROUTER_MODEL")
        or DEFAULT_OPENROUTER_MODEL
    ).strip()
    verify = _build_ssl_context() if base_url.startswith("https://") else False

    extra_body: dict[str, Any] | None = None
    if os.getenv("OPENROUTER_DISABLE_REASONING", "").strip().lower() in {"1", "true", "yes"}:
        extra_body = {"reasoning": {"enabled": False}}

    default_headers = (
        {
            "HTTP-Referer": "https://github.com/abenezer101/rescue-crew-AirBnB",
            "X-Title": "Airbnb Rescue Crew",
        }
        if "openrouter.ai" in base_url
        else None
    )

    return ChatOpenAI(
        model=selected_model,
        api_key=api_key,
        base_url=base_url,
        temperature=temperature,
        max_tokens=512,
        timeout=timeout,
        max_retries=max_retries,
        extra_body=extra_body,
        http_client=httpx.Client(verify=verify, timeout=timeout),
        http_async_client=httpx.AsyncClient(verify=verify, timeout=timeout),
        default_headers=default_headers,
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
    """Format a Lisbon stranded guest ticket concisely for the Triage Supervisor."""
    return (
        f"Ticket {ticket.ticket_id} ({ticket.reservation_id}) | {ticket.guest_name} ({ticket.guest_language}) | "
        f"requested={ticket.guest_requested} | total_paid=EUR {ticket.total_paid:.2f} | "
        f"host={ticket.host_id} | cancelled={bool(ticket.host_cancelled_at)}\n"
        f"Message: \"{ticket.guest_message}\""
    )
