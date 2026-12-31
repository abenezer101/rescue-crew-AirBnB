# Quickstart Validation Guide: Stranded Guest Support Agent Team

**Feature**: `003-stranded-guest-agent-team`

## 1. Configure `.env`

Ensure `.env` exists in the repository root (gitignored) with:

```env
OPENROUTER_API_KEY=sk-or-...
OPENROUTER_MODEL=z-ai/glm-5.3:free
```

## 2. Run the Automated Test Suite (Includes Mock-LLM Agent Team Graph Tests)

```bash
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 3. Run All 60 Real Lisbon Tickets Through the Live Agent Team & Generate Report

```bash
.venv\Scripts\python.exe -m rescue_crew.batch_runner
```

**Expected Output**:
- Processes all 60 tickets (`LIS-TKT-0001`..`LIS-TKT-0060`) over a single persistent FastMCP stdio session.
- Writes `docs/lisbon_60_ticket_results_report.md` and `data/lisbon_60_ticket_run_results.json`.
- Verifies 6/6 safety hand-offs with 0 safety leakage, 0 double-booked listings, 0 over-`total_paid` refunds, and cumulative uplift `<= EUR 9,000.00`.
