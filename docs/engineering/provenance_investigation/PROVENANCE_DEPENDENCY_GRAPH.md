# Provenance Dependency Graph

```text
[Root Cause 1: PHASE_5_FINAL_COMPLETION_AUDIT.md]
  HEAD blob f201d4db (531d8f51... LF / 15884cd4... CRLF) != pinned e5ed00f1...
    ├──> Failure #6: test_research_governance::test_governance_audit_and_authorization
    ├──> Failure #7: test_research_governance::test_manifest_determinism_and_artifact_hashes
    └──> Failure #3 (part 1): test_phase5_closure_package::test_live_closure_manifest_read_only_validation

[Root Cause 2: INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json]
  Uncommitted WT edit (0462ec7c... pm_runner) != HEAD (1f7478f0...) != b481e38a (10d5e58e...)
    └──> Failure #3 (part 2): test_phase5_closure_package::test_live_closure_manifest_read_only_validation

[Root Cause 3: PHASE_5_CLOSURE_PACKAGE_MANIFEST.json]
  WT mutated to FAIL during pre-Prompt-2 test run != HEAD (PASS_PREPARATION_ONLY)
    ├──> Failure #1: test_final_closure_audit
    └──> Failure #2: test_governance_reconciliation

[Root Cause 4: Post-Snapshot Engineering Edits + Untracked Package Drift]
  Prompt 2 edits (validate_phase5_closure_package.py, test_dashboard.py, test_phase5_closure_package.py)
  + updated untracked PM03_C10 / QUARANTINE_DISPOSITION packages
    ├──> Failure #1: test_final_closure_audit
    ├──> Failure #2: test_governance_reconciliation (PM03_C10, QUARANTINE_DISPOSITION)
    ├──> Failure #4: test_phase5_final_completion::test_generated_package_has_expected_control_coverage
    └──> Failure #5: test_phase5_final_completion::test_acceptance_snapshot_recomputes_from_source_and_submission_inputs
```

## Shared vs. Independent Discrepancies

- **Shared**: Failures #6 and #7 share Root Cause 1 (`PHASE_5_FINAL_COMPLETION_AUDIT.md`). Failures #4 and #5 share Root Cause 4 (`final_completion` snapshot drift). Failures #1 and #2 share Root Causes 3 and 4 (`PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`, `PM03_C10_ADJUDICATION_MANIFEST.json`, `QUARANTINE_DISPOSITION_MANIFEST.json`).
- **Independent**: Root Cause 2 (`INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json` uncommitted `pm_runner.py` pin) only directly triggers Failure #3.
