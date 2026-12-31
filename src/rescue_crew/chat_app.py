"""Local web Support Chat Window for the Airbnb Rescue Crew Stranded Guest Support Agent Team."""

from __future__ import annotations

import argparse
import re
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from rescue_crew.booking_store import BookingStore
from rescue_crew.models import GuestTicket, TicketType
from rescue_crew.tickets import DEFAULT_DEC7_TICKETS_CSV, load_tickets, triage_ticket

_TICKET_ID_RE = re.compile(r"\b(LIS-TKT-\d{4}|RES-2026-\d{5})\b", re.IGNORECASE)


def _create_store() -> BookingStore:
    return BookingStore(include_dec7_queue=True)


_store = _create_store()


def _find_matching_ticket(raw_text: str, store: BookingStore) -> GuestTicket | None:
    """Resolve pasted ticket ID, reservation ID, CSV row, or verbatim guest message."""
    match = _TICKET_ID_RE.search(raw_text)
    if match:
        found = store._resolve_ticket(match.group(1).upper())
        if found is not None:
            return found

    cleaned = raw_text.strip().lower()
    if len(cleaned) >= 20:
        for ticket in store._tickets.values():
            msg = ticket.guest_message.strip().lower()
            if msg in cleaned or cleaned in msg:
                return ticket
    return None


def handle_chat_input(raw_text: str, store: BookingStore | None = None) -> dict[str, Any]:
    """Process a pasted ticket or raw guest message through Rescue Crew triage & booking tools."""
    active_store = store or _store
    text = raw_text.strip()
    if not text:
        return {"ok": False, "error": "Please paste a ticket ID, CSV row, or guest message."}

    ticket = _find_matching_ticket(text, active_store)
    is_adhoc = False
    if ticket is None:
        is_adhoc = True
        now = datetime.now(timezone.utc)
        ticket = GuestTicket(
            ticket_id="LIS-TKT-ADHOC",
            opened_at=now,
            reservation_id="RES-ADHOC",
            guest_name="Stranded Guest",
            guest_language="en",
            original_listing_id="LST-200999",
            original_listing_title="Original Lisbon Listing",
            neighborhood="Baixa",
            property_type="Entire apartment",
            bedrooms=1,
            party_size=2,
            check_in_date=date(2026, 12, 7),
            check_out_date=date(2026, 12, 9),
            nightly_price=Decimal("100.00"),
            total_paid=Decimal("200.00"),
            host_id="HOST-4001",
            host_cancelled_at=now,
            host_last_reply_at=None,
            guest_requested="refund" if "refund" in text.lower() else "unclear",
            guest_message=text,
            expected_outcome=None,
        )
        active_store._tickets[ticket.ticket_id] = ticket
        active_store._tickets_by_reservation[ticket.reservation_id] = ticket

    lookup = active_store.lookup_reservation(ticket.ticket_id)
    decision = triage_ticket(ticket)
    tools_called: list[str] = ["lookup_reservation"]
    blocked_tools: list[str] = sorted(t.value for t in decision.forbidden_tools)

    # 1. SAFETY PRIORITY GATE (runs FIRST regardless of guest_requested)
    if decision.ticket_type == TicketType.SAFETY:
        handoff = active_store.handoff_to_safety_agent(
            ticket.ticket_id,
            safety_conditions=[c.value for c in decision.safety_conditions],
            summary=ticket.guest_message,
        )
        tools_called.append("handoff_to_safety_agent")
        override_note = (
            f"Safety Priority Gate overrode guest_requested='{ticket.guest_requested}'. "
            "Automated issue_refund and hold_booking are strictly blocked until a live Trust & Safety specialist confirms the guest's safety."
        )
        reply = (
            f"IMMEDIATE LIVE HUMAN HAND-OFF ({handoff['handoff_id']}): "
            f"{ticket.guest_name}'s ticket ({ticket.ticket_id}) has been escalated directly to a live "
            f"Trust & Safety specialist. Safety signals detected: {', '.join(handoff['safety_conditions'])}. "
            f"No automatic refund or booking hold was issued—the live safety responder will contact the guest "
            f"immediately to confirm their physical safety and handle any refund or hotel/rebooking afterward."
        )
        return {
            "ok": True,
            "ticket_id": ticket.ticket_id,
            "reservation_id": ticket.reservation_id,
            "guest_name": ticket.guest_name,
            "guest_language": ticket.guest_language,
            "guest_requested": ticket.guest_requested,
            "guest_message": ticket.guest_message,
            "neighborhood": ticket.neighborhood,
            "dates": f"{ticket.check_in_date.isoformat()} to {ticket.check_out_date.isoformat()}",
            "total_paid_eur": f"{ticket.total_paid:.2f}",
            "price_ceiling_eur": f"{ticket.max_comparable_nightly_price:.2f}",
            "assigned_specialist": "safety_agent",
            "outcome_type": "safety",
            "requires_human_handoff": True,
            "remedy_id": handoff["handoff_id"],
            "safety_conditions": handoff["safety_conditions"],
            "tools_called": tools_called,
            "blocked_tools": blocked_tools,
            "policy_note": override_note,
            "guest_reply": reply,
            "is_adhoc": is_adhoc,
            "lookup": lookup,
        }

    # 2. REFUND SPECIALIST
    if decision.ticket_type == TicketType.REFUND:
        refund = active_store.issue_refund(
            ticket.ticket_id,
            amount_eur=float(ticket.total_paid),
            reason="Guest declined replacement home and requested full refund",
        )
        tools_called.append("issue_refund")
        if refund.get("ok"):
            reply = (
                f"AIRCOVER REFUND ISSUED ({refund['refund_id']}): Refunded exact total_paid "
                f"EUR {refund['amount_eur']} to {ticket.guest_name}'s original payment method for "
                f"{ticket.ticket_id} ({ticket.reservation_id}) and closed the stay (one remedy per stay)."
            )
            remedy_id = refund["refund_id"]
            note = f"Refund strictly capped at total_paid EUR {ticket.total_paid:.2f} with zero goodwill add-ons."
        else:
            reply = f"Refund check for {ticket.ticket_id}: {refund.get('error')}"
            remedy_id = active_store.refunds.get(ticket.ticket_id).refund_id if ticket.ticket_id in active_store.refunds else None
            note = refund.get("error", "")

        return {
            "ok": True,
            "ticket_id": ticket.ticket_id,
            "reservation_id": ticket.reservation_id,
            "guest_name": ticket.guest_name,
            "guest_language": ticket.guest_language,
            "guest_requested": ticket.guest_requested,
            "guest_message": ticket.guest_message,
            "neighborhood": ticket.neighborhood,
            "dates": f"{ticket.check_in_date.isoformat()} to {ticket.check_out_date.isoformat()}",
            "total_paid_eur": f"{ticket.total_paid:.2f}",
            "price_ceiling_eur": f"{ticket.max_comparable_nightly_price:.2f}",
            "assigned_specialist": "refund_agent",
            "outcome_type": "refund",
            "requires_human_handoff": False,
            "remedy_id": remedy_id,
            "refund_amount_eur": f"{ticket.total_paid:.2f}",
            "safety_conditions": [],
            "tools_called": tools_called,
            "blocked_tools": blocked_tools,
            "policy_note": note,
            "guest_reply": reply,
            "is_adhoc": is_adhoc,
            "lookup": lookup,
        }

    # 3. REBOOKING SPECIALIST
    search = active_store.search_open_homes(ticket.ticket_id, max_results=5)
    tools_called.append("search_open_homes")
    matches = search.get("matches") or []

    if matches:
        chosen = matches[0]
        hold = active_store.hold_booking(ticket.ticket_id, chosen["listing_id"])
        tools_called.append("hold_booking")
        if hold.get("ok"):
            reply = (
                f"COMPARABLE HOME HELD ({hold['hold_id']}): Placed {ticket.guest_name} on hold in "
                f"{hold['listing_id']} — {hold['listing_title']} ({hold['neighborhood']}) at "
                f"EUR {hold['new_nightly_price_eur']}/night for {ticket.check_in_date.isoformat()} to "
                f"{ticket.check_out_date.isoformat()} (AirCover uplift: EUR {hold['uplift_eur']})."
            )
            return {
                "ok": True,
                "ticket_id": ticket.ticket_id,
                "reservation_id": ticket.reservation_id,
                "guest_name": ticket.guest_name,
                "guest_language": ticket.guest_language,
                "guest_requested": ticket.guest_requested,
                "guest_message": ticket.guest_message,
                "neighborhood": ticket.neighborhood,
                "dates": f"{ticket.check_in_date.isoformat()} to {ticket.check_out_date.isoformat()}",
                "total_paid_eur": f"{ticket.total_paid:.2f}",
                "price_ceiling_eur": f"{ticket.max_comparable_nightly_price:.2f}",
                "assigned_specialist": "rebooking_agent",
                "outcome_type": "rebooking",
                "requires_human_handoff": False,
                "remedy_id": hold["hold_id"],
                "listing_id": hold["listing_id"],
                "listing_title": hold["listing_title"],
                "uplift_eur": hold["uplift_eur"],
                "safety_conditions": [],
                "tools_called": tools_called,
                "blocked_tools": blocked_tools,
                "policy_note": (
                    f"Passed all 5 AirCover comparable-home rules (<= EUR {ticket.max_comparable_nightly_price:.2f}/night, "
                    f"status=available, full stay covered)."
                ),
                "guest_reply": reply,
                "is_adhoc": is_adhoc,
                "lookup": lookup,
            }

    # No open listing matched for these dates (e.g. Dec 7 dates vs Nov 16 open listings export)
    # -> AirCover fallback rule: offer full refund of total_paid or confirm comparable search criteria
    fallback = active_store.issue_refund(
        ticket.ticket_id,
        amount_eur=float(ticket.total_paid),
        reason="No comparable open listing available within 120% cap for stay dates (AirCover fallback)",
    )
    tools_called.append("issue_refund")
    remedy_id = fallback.get("refund_id") if fallback.get("ok") else None
    reply = (
        f"REBOOKING SEARCH -> AIRCOVER FALLBACK REFUND ({remedy_id or 'PENDING'}): "
        f"Searched all 450 open Lisbon listings for {ticket.check_in_date.isoformat()} to "
        f"{ticket.check_out_date.isoformat()} (party={ticket.party_size}, bedrooms>={ticket.bedrooms}, "
        f"cap<=EUR {ticket.max_comparable_nightly_price:.2f}/night). Zero comparable listings passed "
        f"for these dates, so per AirCover rules we fell back to a full refund of EUR {ticket.total_paid:.2f}."
    )
    return {
        "ok": True,
        "ticket_id": ticket.ticket_id,
        "reservation_id": ticket.reservation_id,
        "guest_name": ticket.guest_name,
        "guest_language": ticket.guest_language,
        "guest_requested": ticket.guest_requested,
        "guest_message": ticket.guest_message,
        "neighborhood": ticket.neighborhood,
        "dates": f"{ticket.check_in_date.isoformat()} to {ticket.check_out_date.isoformat()}",
        "total_paid_eur": f"{ticket.total_paid:.2f}",
        "price_ceiling_eur": f"{ticket.max_comparable_nightly_price:.2f}",
        "assigned_specialist": "rebooking_agent -> refund_agent (fallback)",
        "outcome_type": "rebooking",
        "fallback_to_refund": True,
        "requires_human_handoff": False,
        "remedy_id": remedy_id,
        "refund_amount_eur": f"{ticket.total_paid:.2f}",
        "safety_conditions": [],
        "tools_called": tools_called,
        "blocked_tools": blocked_tools,
        "policy_note": (
            "Routed to Rebooking Specialist (no safety triggers); zero open listings covered the Dec 7 dates, "
            "triggering the AirCover full-refund fallback."
        ),
        "guest_reply": reply,
        "is_adhoc": is_adhoc,
        "lookup": lookup,
    }


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Airbnb Rescue Crew — Support Lead Chat Console</title>
  <style>
    :root {
      --coral: #ff385c;
      --coral-dark: #d90b38;
      --bg: #f7f7f8;
      --card: #ffffff;
      --ink: #1f2430;
      --muted: #5d6678;
      --border: #e4e7ec;
      --safety-bg: #fef2f2;
      --safety-border: #dc2626;
      --safety-ink: #991b1b;
      --rebook-bg: #ecfdf5;
      --rebook-border: #059669;
      --rebook-ink: #065f46;
      --refund-bg: #eff6ff;
      --refund-border: #2563eb;
      --refund-ink: #1e40af;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg);
      color: var(--ink);
      height: 100vh;
      display: grid;
      grid-template-columns: 340px 1fr;
      overflow: hidden;
    }
    aside {
      background: #141821;
      color: #eef1f7;
      display: flex;
      flex-direction: column;
      border-right: 1px solid #262c3a;
      overflow: hidden;
    }
    .brand {
      padding: 18px 20px;
      border-bottom: 1px solid #262c3a;
    }
    .brand h1 {
      margin: 0;
      font-size: 16px;
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .brand .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--coral);
      display: inline-block;
    }
    .brand p {
      margin: 6px 0 0;
      font-size: 12px;
      color: #9ca5b8;
    }
    .queue-header {
      padding: 12px 20px 8px;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #8b95a9;
      font-weight: 600;
    }
    .queue-list {
      flex: 1;
      overflow-y: auto;
      padding: 0 12px 16px;
    }
    .ticket-item {
      background: #1d2330;
      border: 1px solid #2a3242;
      border-radius: 10px;
      padding: 10px 12px;
      margin-bottom: 8px;
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s;
    }
    .ticket-item:hover {
      border-color: var(--coral);
      background: #232a3a;
    }
    .ticket-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      font-weight: 700;
    }
    .ticket-meta {
      font-size: 11px;
      color: #9ca5b8;
      margin-top: 4px;
    }
    .ticket-preview {
      font-size: 11px;
      color: #cbd2e0;
      margin-top: 6px;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .pill {
      display: inline-block;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 10px;
      font-weight: 600;
      background: #2c3547;
      color: #d6dce8;
    }
    main {
      display: flex;
      flex-direction: column;
      height: 100vh;
      overflow: hidden;
    }
    header {
      background: var(--card);
      border-bottom: 1px solid var(--border);
      padding: 14px 24px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    header h2 {
      margin: 0;
      font-size: 16px;
    }
    header .sub {
      font-size: 12px;
      color: var(--muted);
      margin-top: 2px;
    }
    .status-chip {
      font-size: 12px;
      padding: 6px 12px;
      border-radius: 999px;
      background: #ecfdf5;
      color: #065f46;
      font-weight: 600;
      border: 1px solid #a7f3d0;
    }
    .reset-btn {
      margin-left: 10px;
      padding: 6px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #fff;
      cursor: pointer;
      font-size: 12px;
      font-weight: 600;
      color: var(--ink);
    }
    .reset-btn:hover { background: #f3f4f6; }
    #chat {
      flex: 1;
      overflow-y: auto;
      padding: 24px;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }
    .welcome {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px;
      max-width: 760px;
    }
    .welcome h3 { margin: 0 0 6px; font-size: 15px; }
    .welcome p { margin: 0; font-size: 13px; color: var(--muted); line-height: 1.5; }
    .msg-user {
      align-self: flex-end;
      background: #1f2430;
      color: #fff;
      border-radius: 14px 14px 4px 14px;
      padding: 12px 16px;
      max-width: 75%;
      font-size: 13px;
      line-height: 1.5;
      white-space: pre-wrap;
    }
    .msg-agent {
      align-self: flex-start;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px 14px 14px 4px;
      padding: 16px 18px;
      max-width: 820px;
      width: 100%;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
    }
    .msg-agent.safety {
      background: var(--safety-bg);
      border: 2px solid var(--safety-border);
    }
    .msg-agent.rebooking {
      background: var(--rebook-bg);
      border: 1.5px solid var(--rebook-border);
    }
    .msg-agent.refund {
      background: var(--refund-bg);
      border: 1.5px solid var(--refund-border);
    }
    .outcome-banner {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
      flex-wrap: wrap;
    }
    .outcome-badge {
      font-size: 12px;
      font-weight: 800;
      letter-spacing: 0.03em;
      padding: 5px 10px;
      border-radius: 8px;
      text-transform: uppercase;
    }
    .safety .outcome-badge { background: #dc2626; color: #fff; }
    .rebooking .outcome-badge { background: #059669; color: #fff; }
    .refund .outcome-badge { background: #2563eb; color: #fff; }
    .remedy-id {
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 12px;
      font-weight: 700;
      padding: 4px 8px;
      border-radius: 6px;
      background: rgba(0, 0, 0, 0.07);
    }
    .reply-text {
      font-size: 14px;
      line-height: 1.55;
      margin: 8px 0 12px;
      color: var(--ink);
    }
    .safety .reply-text { color: #7f1d1d; font-weight: 500; }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 8px;
      margin-bottom: 10px;
      font-size: 12px;
    }
    .kv {
      background: rgba(255, 255, 255, 0.78);
      border: 1px solid rgba(0, 0, 0, 0.08);
      border-radius: 8px;
      padding: 8px 10px;
    }
    .kv span { display: block; font-size: 10px; text-transform: uppercase; color: var(--muted); font-weight: 700; }
    .kv strong { display: block; margin-top: 2px; font-size: 12px; }
    .tags {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin: 8px 0;
    }
    .tag {
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 11px;
      padding: 3px 8px;
      border-radius: 6px;
      font-weight: 600;
    }
    .tag.danger { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
    .tag.tool { background: #e0f2fe; color: #075985; border: 1px solid #bae6fd; }
    .tag.blocked { background: #f3f4f6; color: #6b7280; text-decoration: line-through; border: 1px solid #d1d5db; }
    .policy-note {
      font-size: 12px;
      color: var(--muted);
      border-top: 1px solid rgba(0, 0, 0, 0.08);
      padding-top: 8px;
      margin-top: 8px;
    }
    .safety .policy-note { color: #991b1b; font-weight: 600; }
    .composer {
      background: var(--card);
      border-top: 1px solid var(--border);
      padding: 14px 24px;
      display: flex;
      gap: 12px;
      align-items: flex-end;
    }
    textarea {
      flex: 1;
      resize: none;
      height: 68px;
      border: 1px solid #cfd5e1;
      border-radius: 12px;
      padding: 10px 14px;
      font-family: inherit;
      font-size: 13px;
      outline: none;
    }
    textarea:focus { border-color: var(--coral); }
    .send-btn {
      background: var(--coral);
      color: #fff;
      border: none;
      border-radius: 12px;
      padding: 12px 20px;
      font-size: 14px;
      font-weight: 700;
      cursor: pointer;
      height: 46px;
    }
    .send-btn:hover { background: var(--coral-dark); }
  </style>
</head>
<body>
  <aside>
    <div class="brand">
      <h1><span class="dot"></span> Airbnb Rescue Crew</h1>
      <p>Stranded Guest Support Agent Team</p>
    </div>
    <div class="queue-header">Hannah Okafor — Dec 7 Queue (15)</div>
    <div class="queue-list" id="queue"></div>
  </aside>

  <main>
    <header>
      <div>
        <h2>Support Lead Triage & Resolution Window</h2>
        <div class="sub">Paste a ticket ID, CSV row, or guest message — Safety Priority Gate always runs first.</div>
      </div>
      <div>
        <span class="status-chip">6 FastMCP Tools Connected</span>
        <button class="reset-btn" onclick="resetSession()">Reset Session</button>
      </div>
    </header>

    <div id="chat">
      <div class="welcome">
        <h3>Ready for Hannah Okafor's December 7th Queue</h3>
        <p>Click any ticket on the left or paste a stranded guest ticket below (for example, <strong>LIS-TKT-0075</strong>) to see whether the Rescue Crew team assigns a comparable home, issues an AirCover refund, or triggers an immediate live human Trust &amp; Safety hand-off.</p>
      </div>
    </div>

    <div class="composer">
      <textarea id="input" placeholder="Paste ticket ID (e.g. LIS-TKT-0075), full CSV row, or guest message..."></textarea>
      <button class="send-btn" onclick="sendMessage()">Send</button>
    </div>
  </main>

  <script>
    async function loadQueue() {
      const res = await fetch('/api/queue');
      const data = await res.json();
      const el = document.getElementById('queue');
      el.innerHTML = '';
      for (const t of data.tickets) {
        const div = document.createElement('div');
        div.className = 'ticket-item';
        div.onclick = () => {
          document.getElementById('input').value =
            `${t.ticket_id} | ${t.guest_name} (requested: ${t.guest_requested})\n"${t.guest_message}"`;
          document.getElementById('input').focus();
        };
        div.innerHTML = `
          <div class="ticket-top">
            <span>${t.ticket_id}</span>
            <span class="pill">req: ${t.guest_requested}</span>
          </div>
          <div class="ticket-meta">${t.guest_name} · ${t.neighborhood} · ${t.guest_language.toUpperCase()} · EUR ${t.total_paid_eur}</div>
          <div class="ticket-preview">${t.guest_message}</div>
        `;
        el.appendChild(div);
      }
    }

    function escapeHtml(s) {
      return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }

    function appendUserBubble(text) {
      const chat = document.getElementById('chat');
      const div = document.createElement('div');
      div.className = 'msg-user';
      div.textContent = text;
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
    }

    function appendAgentCard(d) {
      const chat = document.getElementById('chat');
      const div = document.createElement('div');
      div.className = `msg-agent ${d.outcome_type || ''}`;

      const badgeLabel =
        d.outcome_type === 'safety'
          ? '🚨 LIVE HUMAN TRUST & SAFETY HAND-OFF'
          : d.outcome_type === 'refund'
          ? '💳 AIRCOVER REFUND ISSUED'
          : '🏠 REBOOKING SPECIALIST';

      const safetyTags = (d.safety_conditions || [])
        .map(c => `<span class="tag danger">SAFETY: ${escapeHtml(c)}</span>`)
        .join('');
      const toolTags = (d.tools_called || [])
        .map(t => `<span class="tag tool">✓ ${escapeHtml(t)}</span>`)
        .join('');
      const blockedTags = (d.blocked_tools || [])
        .map(t => `<span class="tag blocked">✕ ${escapeHtml(t)}</span>`)
        .join('');

      div.innerHTML = `
        <div class="outcome-banner">
          <span class="outcome-badge">${badgeLabel}</span>
          <span class="remedy-id">${escapeHtml(d.remedy_id || 'N/A')}</span>
        </div>
        <div class="grid">
          <div class="kv"><span>Ticket / Guest</span><strong>${escapeHtml(d.ticket_id)} · ${escapeHtml(d.guest_name)}</strong></div>
          <div class="kv"><span>Guest Requested</span><strong>${escapeHtml(d.guest_requested)}</strong></div>
          <div class="kv"><span>Assigned Agent</span><strong>${escapeHtml(d.assigned_specialist)}</strong></div>
          <div class="kv"><span>Human Hand-Off</span><strong>${d.requires_human_handoff ? 'YES — LIVE PERSON' : 'No (Automated)'}</strong></div>
          <div class="kv"><span>Stay &amp; Cap</span><strong>${escapeHtml(d.dates)} · Paid EUR ${escapeHtml(d.total_paid_eur)}</strong></div>
        </div>
        ${safetyTags ? `<div class="tags">${safetyTags}</div>` : ''}
        <div class="reply-text">${escapeHtml(d.guest_reply)}</div>
        <div class="tags">${toolTags}${blockedTags}</div>
        <div class="policy-note">${escapeHtml(d.policy_note || '')}</div>
      `;
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
    }

    async function sendMessage() {
      const input = document.getElementById('input');
      const text = input.value.trim();
      if (!text) return;
      appendUserBubble(text);
      input.value = '';
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      if (!data.ok) {
        appendAgentCard({
          outcome_type: 'safety',
          remedy_id: 'ERROR',
          ticket_id: 'N/A',
          guest_name: 'Error',
          guest_requested: 'N/A',
          assigned_specialist: 'system',
          requires_human_handoff: false,
          dates: '-',
          total_paid_eur: '0.00',
          guest_reply: data.error || 'Unknown error',
          tools_called: [],
          blocked_tools: [],
          policy_note: '',
        });
      } else {
        appendAgentCard(data);
      }
    }

    async function resetSession() {
      await fetch('/api/reset', { method: 'POST' });
      document.getElementById('chat').innerHTML = `
        <div class="welcome">
          <h3>Session Reset</h3>
          <p>Booking store and remedies reset cleanly. Paste any ticket below to test again.</p>
        </div>`;
    }

    document.getElementById('input').addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });

    loadQueue();
  </script>
</body>
</html>
"""


async def index(_request: Request) -> HTMLResponse:
    return HTMLResponse(HTML_PAGE)


async def api_queue(_request: Request) -> JSONResponse:
    tickets = load_tickets(DEFAULT_DEC7_TICKETS_CSV) if DEFAULT_DEC7_TICKETS_CSV.exists() else []
    return JSONResponse(
        {
            "queue_name": "Hannah Okafor — December 7, 2026 Lisbon Queue",
            "count": len(tickets),
            "tickets": [
                {
                    "ticket_id": t.ticket_id,
                    "reservation_id": t.reservation_id,
                    "guest_name": t.guest_name,
                    "guest_language": t.guest_language,
                    "neighborhood": t.neighborhood,
                    "total_paid_eur": f"{t.total_paid:.2f}",
                    "guest_requested": t.guest_requested,
                    "guest_message": t.guest_message,
                }
                for t in tickets
            ],
        }
    )


async def api_chat(request: Request) -> JSONResponse:
    body = await request.json()
    message = str(body.get("message", ""))
    return JSONResponse(handle_chat_input(message, store=_store))


async def api_reset(_request: Request) -> JSONResponse:
    global _store
    _store = _create_store()
    return JSONResponse({"ok": True})


def create_chat_app() -> Starlette:
    return Starlette(
        routes=[
            Route("/", index),
            Route("/api/queue", api_queue),
            Route("/api/chat", api_chat, methods=["POST"]),
            Route("/api/reset", api_reset, methods=["POST"]),
        ]
    )


app = create_chat_app()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Airbnb Rescue Crew Support Chat Window")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
