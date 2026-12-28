# Test Isolation Audit

## Isolation Verification

- **Closure & package tests**: `test_phase5_closure_package.py` builds/validates in `tempfile.TemporaryDirectory()` and uses `ProtectedArtifactGuard`; `validate_phase5_closure_package.py` defaults to `write_manifest=False`.
- **Dashboard HTTP tests**: `test_dashboard.py` uses in-process `_InMemorySocket` dispatch with zero network sockets, zero ports, and zero proxy dependence.
- **Provider tests**: `test_providers.py`, `test_non_destructive_framework.py`, and `test_governance_regression.py` use `monkeypatch` / mocks and never construct live SDK clients or make API calls.
- **Protected artifact guard**: `scripts/run_engineering_tests.py` snapshots `ProtectedArtifactGuard(ROOT)` before execution and asserts zero mutations after execution without ever restoring files automatically.
- **Note on dataset generator tests**: `test_dataset_migration.py` and `test_structured_profile_adapter.py` deterministically regenerate `results/processed/adapted_candidate_inputs_v1.json` and `results/processed/dataset_qa_summary.json` (both now emit portable repo-relative POSIX paths per Prompt 1).
