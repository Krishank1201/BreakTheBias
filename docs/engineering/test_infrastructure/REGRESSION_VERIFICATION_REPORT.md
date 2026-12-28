# Regression Verification Report

## Full Suite Summary (`python -m pytest -q`)

- **Environment**: `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe` (Python `3.13.2`)
- **Total collected**: **307** tests (300 original + 2 from Prompt 1 + 4 in `test_non_destructive_framework.py` + 1 separated read-only live closure check)
- **PASSED**: **299** (including all 14 previously failing `tests/test_dashboard.py` HTTP tests, `tests/test_phase5_closure_package.py::test_source_artifacts_unchanged`, `tests/test_repository_integrity.py`, and `tests/test_non_destructive_framework.py`)
- **SKIPPED**: **1** (existing skip in suite)
- **FAILED (`BLOCKED_BY_HISTORICAL_PROVENANCE`)**: **7**
  1. `tests/test_final_closure_audit.py::test_current_source_evidence_is_not_ready_and_all_decisions_remain_pending`
  2. `tests/test_governance_reconciliation.py::GovernanceReconciliationTests::test_package_validates_against_source_csvs_and_hashes`
  3. `tests/test_phase5_closure_package.py::Phase5ClosurePackageTests::test_live_closure_manifest_read_only_validation`
  4. `tests/test_phase5_final_completion.py::test_generated_package_has_expected_control_coverage`
  5. `tests/test_phase5_final_completion.py::test_acceptance_snapshot_recomputes_from_source_and_submission_inputs`
  6. `tests/test_research_governance.py::ResearchGovernanceTests::test_governance_audit_and_authorization`
  7. `tests/test_research_governance.py::ResearchGovernanceTests::test_manifest_determinism_and_artifact_hashes`
- **BLOCKED_BY_ENVIRONMENT**: **0** (dashboard tests now run deterministically in-process without proxy/network dependence)

## Non-Destructive Verification

- `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json` and all protected research artifacts were **not** modified by any test in the refactored suite.
- `git diff --check` exited `0`.
