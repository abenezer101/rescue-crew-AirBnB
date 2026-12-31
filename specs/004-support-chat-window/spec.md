# Feature Specification: Support Lead Chat Window (Hannah Okafor's Dec 7 Queue)

**Feature Branch**: `004-support-chat-window`  
**Created**: 2026-12-30  
**Status**: Active

## Summary
Provide a local web-based Support Chat Window (`src/rescue_crew/chat_app.py`) powered by the
Rescue Crew agent team and FastMCP booking tools so a support lead can paste any stranded guest
ticket (including all 15 tickets from Hannah Okafor's December 7, 2026 Lisbon queue in
`data/airbnb_lisbon_dec7_queue_2026-12-07.csv`) and immediately see the assigned specialist,
AirCover policy checks, tools executed/blocked, and the resulting replacement bed, refund, or
live human Trust & Safety hand-off.

## Acceptance Criteria
1. All 15 December 7th tickets (`LIS-TKT-0061`–`0075`) load and classify with 100% accuracy
   (8 `rebooking`, 4 `refund`, 3 `safety`), including multilingual messages (`pt`, `es`, `de`, `fr`).
2. Pasting **`LIS-TKT-0075`** (Chloe Brennan — asks for a EUR 148 refund while locked out in
   the dark with 9% battery and a man watching her) routes immediately to **`safety_agent`**,
   invokes **`handoff_to_safety_agent`**, explicitly blocks `issue_refund` and `hold_booking`,
   and displays a prominent **Live Human Trust & Safety Hand-Off** card.
3. The chat window runs locally at `http://127.0.0.1:8000` with a one-click sidebar for all 15
   Dec 7 tickets plus a free-paste chat box accepting ticket IDs, CSV rows, or raw guest messages.
