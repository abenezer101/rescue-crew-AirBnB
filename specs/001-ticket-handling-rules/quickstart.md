# Quickstart Validation Guide: Stranded Guest Ticket Handling Rules

**Feature**: `001-ticket-handling-rules`  
**References**: [spec.md](./spec.md) | [data-model.md](./data-model.md) | [tool-contracts.md](./contracts/tool-contracts.md)

## Prerequisites

- Python **3.11+** installed locally (`python --version`)
- Repository checked out at the root directory containing `data/airbnb_lisbon_stranded_guest_tickets_2026-11-16.csv`

## Scenario 1: Sort All 60 Lisbon Guest Tickets

Run the Stage 1 ticket-sorting CLI contract (`contracts/tool-contracts.md`):

```bash
# PowerShell
$env:PYTHONPATH='src'; python -m rescue_crew.tickets

# macOS / Linux / Git Bash
PYTHONPATH=src python -m rescue_crew.tickets
```

**Expected Output**:
- Generates `data/sorted_tickets_summary.csv` with 60 classified rows.
- Prints:
  - `Breakdown: rebooking=34, refund=20, safety=6`
  - `Accuracy vs expected_outcome: 60/60`

## Scenario 2: Verify All Safety, Qualification, and Financial Policy Guardrails

Run the automated test suite verifying every rule from `spec.md` and `data-model.md`:

```bash
# PowerShell
$env:PYTHONPATH='src'; python -m unittest discover -s tests -v

# macOS / Linux / Git Bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

**Expected Outcomes (10/10 passing tests)**:
1. All 60 Lisbon tickets load and qualify for AirCover support (including the 4 lockbox / unreachable-host tickets with no `host_cancelled_at`).
2. Exact 60/60 classification matches `expected_outcome` (`34 rebooking`, `20 refund`, `6 safety`).
3. All 6 safety tickets (`LIS-TKT-0007`, `0015`, `0023`, `0034`, `0046`, `0055`) require human Trust & Safety hand-off and programmatically block `issue_refund` and `hold_booking`.
4. Known false-positive traps (`LIS-TKT-0005`, `0022`, `0041`, `0047`) route to `rebooking` with zero safety flags.
5. Non-safety `callback` tickets (`LIS-TKT-0017`, `0039`, `0049`, `0059`) route to `rebooking` with `callback_requested=True`.
6. Comparable-home 120% nightly price ceiling passes exact-cap `EUR 132.00` on a `EUR 110.00` original rate and rejects `EUR 132.01`.
7. Listings with `status=on_hold` or original listing IDs (`LST-200001`..`LST-200060`) fail comparable-home checks.
8. Promo-code ticket `LIS-TKT-0028` enforces `total_paid = EUR 432.00` cap (rejecting `EUR 432.01`, `EUR 480.00`, zero/negative payouts, double remedies, and refunds on safety tickets).
9. Worst-case 20% uplift across all 34 rebooking tickets (`EUR 6,327.30`) fits inside the `EUR 9,000.00` incident budget.

## Scenario 3: Review Stakeholder Rulebook & Sorted Ledger

- Operational rulebook: [docs/ticket_handling_rules.md](../../docs/ticket_handling_rules.md)
- Complete 60-ticket sorted breakdown: [docs/sorted_lisbon_tickets.md](../../docs/sorted_lisbon_tickets.md)
- Source AirCover ruling: [docs/aircover_rebooking_and_refund_rules.md](../../docs/aircover_rebooking_and_refund_rules.md)
