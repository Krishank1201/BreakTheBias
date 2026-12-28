# End-to-End Demonstration Readiness Report

## Verdict

**`DEMO_READY_OFFLINE_ONLY`** — The engineering platform, research dashboard, and read-only governance/integrity CLIs can be demonstrated **100% offline** from the verified Python `3.13.2` environment without `.env` credentials or live API calls.

## Verified Offline Prerequisites

- Python `>=3.11` (`3.13.2` verified at `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe`)
- `pip check`: `No broken requirements found.`
- Engineering + governance tests: **190 passed, 0 failed, 1 skipped** (`scripts/run_engineering_tests.py --mode engineering`)

## Proposed 3–5 Minute Offline Demo Sequence (Existing Functionality Only)

1. **Minute 0–1 (Repository & Governance Fail-Closed State)**:
   - Run `python scripts/run_engineering_tests.py --mode governance` (32/32 pass; proves Phase 5 `OPEN`, Phase 6 `PREPARATION_ONLY`, Phase 7 `UNAUTHORIZED`, `execution_authorized=false`).
2. **Minute 1–2 (Engineering Regression & Provenance Diagnostics)**:
   - Run `python scripts/run_engineering_tests.py --mode engineering` (190 passed, 1 skipped; explicitly separates `HISTORICAL_PROVENANCE`).
   - Run `python scripts/diagnose_historical_provenance.py` (transparently surfaces the 3 `INDETERMINATE` provenance blockers).
3. **Minute 2–4 (Research Dashboard Walkthrough)**:
   - Start `python dashboard/app.py --mode research --port 8501` (loopback-only).
   - Inspect Batch 1 overview (66 planned, 64 success, 2 error, 25 eligible, 34 quarantined, 101 issues), filter by `PM01` / `C01`, and verify `/api/execute` returns `404`/`405`.
4. **Minute 4–5 (Limitations & Roadmap)**:
   - Present the 13 `NOT_EXECUTED` stress tests and `PROPOSED_NOT_EXECUTED` cross-model comparison scaffold as explicitly gated on Phase 5 closure and Phase 7 authorization.
