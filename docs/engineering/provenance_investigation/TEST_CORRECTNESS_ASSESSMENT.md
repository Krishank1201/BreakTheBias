# Test Correctness Assessment

## Classification of All Seven Failing Tests

All 7 failing tests are **correctly implemented read-only provenance guards** (Categories **A**, **B**, and **E** — zero test-implementation defects):

- **Category A + E (Correct tests exposing genuine historical provenance discrepancies requiring human adjudication)**:
  - `tests/test_research_governance.py::ResearchGovernanceTests::test_governance_audit_and_authorization`
  - `tests/test_research_governance.py::ResearchGovernanceTests::test_manifest_determinism_and_artifact_hashes`
  - `tests/test_phase5_closure_package.py::Phase5ClosurePackageTests::test_live_closure_manifest_read_only_validation`
- **Category A + B + E (Correct tests exposing snapshot drift after upstream manifest mutations and Prompt 2 engineering fixes; cannot be resolved mechanically without custodian rebuild authorization)**:
  - `tests/test_final_closure_audit.py::test_current_source_evidence_is_not_ready_and_all_decisions_remain_pending`
  - `tests/test_governance_reconciliation.py::GovernanceReconciliationTests::test_package_validates_against_source_csvs_and_hashes`
  - `tests/test_phase5_final_completion.py::test_generated_package_has_expected_control_coverage`
  - `tests/test_phase5_final_completion.py::test_acceptance_snapshot_recomputes_from_source_and_submission_inputs`

None of these 7 tests should be weakened, bypassed, or patched to force a green suite.
