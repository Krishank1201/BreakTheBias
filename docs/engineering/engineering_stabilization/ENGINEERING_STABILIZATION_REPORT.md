# Engineering Stabilization Report

## Summary

Engineering and governance regression testing is now decoupled from unresolved `HISTORICAL_PROVENANCE` blockers via `scripts/run_engineering_tests.py` while keeping all historical assertions intact and preserving all protected research artifacts.

## Verification Results

1. **Governance Regression (`scripts/run_engineering_tests.py --mode governance`)**:
   - Selected: 3 modules (`test_live_execution_authorization.py`, `test_phase7_engineering.py`, `test_governance_regression.py`); Excluded: 40 (`20 ENGINEERING_REGRESSION`, `20 HISTORICAL_PROVENANCE`).
   - Result: **32 passed, 0 failed, 0 skipped** (`exit_code: 0`, `protected_artifacts_unchanged: true`).
2. **Engineering + Governance Regression (`scripts/run_engineering_tests.py --mode engineering`, run twice)**:
   - Selected: 23 modules (`20 ENGINEERING_REGRESSION` + `3 GOVERNANCE_AUTHORIZATION`); Excluded: 20 (`HISTORICAL_PROVENANCE`).
   - Run 1: **190 passed, 0 failed, 1 skipped** (`exit_code: 0`, `protected_artifacts_unchanged: true`).
   - Run 2: **190 passed, 0 failed, 1 skipped** (`exit_code: 0`, `protected_artifacts_unchanged: true`).
3. **Historical Provenance Diagnostics (`scripts/diagnose_historical_provenance.py`)**:
   - Reports `INDETERMINATE` for the 3 upstream provenance blockers (`PHASE_5_FINAL_COMPLETION_AUDIT.md`, `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`, `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`).
4. **Full Suite Status**:
   - Complete `pytest -q` remains blocked on the **7** `HISTORICAL_PROVENANCE` tests (last full run: `299 passed, 1 skipped, 7 failed` prior to adding the 4 new passing tests in `test_governance_regression.py` and `test_historical_diagnostics.py`, bringing expected full-suite total to 311 with those same 7 `HISTORICAL_PROVENANCE` failures).
5. **Governance State**:
   - Phase 5: `OPEN`, Phase 6: `PREPARATION_ONLY`, Phase 7: `UNAUTHORIZED`, `execution_authorized=false`.
