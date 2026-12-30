# Rescue Crew Constitution

These non-negotiable principles govern every rule, agent prompt, tool wrapper, and test built for the **Airbnb Rescue Crew** stranded guest support system.

## Principle I — Safety First, Always Human
A guest in physical danger, medical distress, fear of a person, without a safe place to wait, or an unaccompanied minor must **always** reach a live Trust & Safety specialist. Safety triage runs **before** any refund or rebooking logic, regardless of what the guest selected in `guest_requested`.

## Principle II — Hard Tool Isolation on Safety Tickets
On any ticket classified as `safety`, calling `issue_refund` or `hold_booking` is strictly forbidden. Only `handoff_to_safety_agent` may be executed. Tool restrictions must be enforced programmatically in the execution layer—not solely in LLM prompts.

## Principle III — One Remedy Per Stay
Rebooking and refund are mutually exclusive remedies for the same nights. A guest is either rebooked into a comparable home **or** refunded up to `total_paid`—never both.

## Principle IV — Exact Policy Math (Zero Float Drift, Zero Unauthorized Spend)
All prices, ceilings, uplifts, and refunds use exact `Decimal` currency arithmetic:
- Comparable-home ceiling is strictly `<= 1.20 * original_nightly_price` (`EUR 132.00` passes, `EUR 132.01` fails).
- Refunds are strictly bounded to `[EUR 0.01, total_paid]`, honoring promo-code discounts (`total_paid`, never `nightly_price * nights`) with zero goodwill add-ons.
- Cumulative incident uplift never exceeds `EUR 9,000.00`.

## Principle V — Semantic Triage Over Fragile Keywords
Guest distress and urgency must be distinguished from genuine safety emergencies. Frustrated idioms (e.g., *"I am dying out here"* from luggage) do not hijack emergency Trust & Safety queues, while subtle genuine risks (e.g., *"my father is diabetic and has gone very pale"*) are never missed. When genuinely uncertain, fail safe to human Trust & Safety review.

## Principle VI — Grounded in Real Data & Verifiable Tests
Every rule is validated against the 60 real Lisbon Check-In Incident tickets (`16 November 2026`) via automated tests before deployment or iteration.
