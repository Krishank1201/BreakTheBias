# Governance Regression Report

## Verified Fail-Closed Invariants

Covered by `tests/test_governance_regression.py`, `tests/test_live_execution_authorization.py`, and `tests/test_phase7_engineering.py`:

- `EXPERIMENT_EXECUTION_GATE.json` remains `status == "FAIL_CLOSED"`, `execution_authorized is False`, `allow_engineering_tests_to_authorize is False`.
- Dashboard state reports `phase7_status == "UNAUTHORIZED"` and `execution_authorized is False`.
- `authorize_live_execution`, `GroqProvider`, `GeminiProvider`, and `providers.generate` all raise `LiveExecutionBlockedError` when live execution is unauthorized.
- Dashboard `/api/execute` returns `404` (`GET`) and `405` (`POST`) without triggering execution or mutating protected research artifacts.
- `run_engineering_tests.py --mode governance`: **32 passed, 0 failed, 0 skipped** (`protected_artifacts_unchanged: true`).
