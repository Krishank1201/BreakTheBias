# Historical Provenance Investigation Report

## Executive Summary

All 7 failing tests in the post-Prompt-2 regression suite (`299 passed, 1 skipped, 7 failed`) were traced in read-only mode without modifying any protected artifact, manifest, or governance state.

## Verified Facts vs. Test Observations

- **Verified fact (Git object database)**: `HEAD` is `eeb18250f5ab66bf686ee92073cb3928ca2a828e` (`main`, 40 commits) plus unmerged commit `7b70ee97528e56f4f378d4a766f36b5e750a5373` (`research/phase5-ai-assisted-reviews`). Zero Git objects are missing locally; `git ls-remote origin` is blocked by `schannel: SEC_E_UNTRUSTED_ROOT (0x80090325)`.
- **Verified fact (Root Discrepancy 1 — Unrecovered Historical Audit Pin)**: `docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md` has only one Git blob (`f201d4db4b11e62befe275f4d14b22eb12f0c2be`, commit `a66318c`, LF SHA-256 `531d8f51a55e...`, CRLF `15884cd47548...`). Both `ARTIFACT_PROVENANCE_REGISTER.csv` and `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json` pin `e5ed00f1864afb4af1a22fe...`, which does not exist in local Git history.
- **Verified fact (Root Discrepancy 2 — Uncommitted Reviewer 4 Manifest Edit)**: `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json` in the working tree pins `experiments/pm_runner.py` to `0462ec7c...` (`24,601` bytes), whereas `HEAD` (`eeb1825`) pins `3224842e...` (`23,842` bytes) and `b481e38a` pins `37695065...` (`22,583` bytes; CRLF manifest hash `10d5e58e...`).
- **Verified fact (Root Discrepancy 3 — Pre-Prompt-2 Closure Manifest Mutation)**: `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json` was overwritten in the working tree (`"validation_status": "FAIL"`) when `test_phase5_closure_package.py` ran `validate_phase5_closure_package.py` prior to Prompt 2's read-only refactor. Its clean `HEAD` blob (`398c66102fdb...` LF / `fd89fca42be5...` CRLF) is recoverable from Git.
- **Verified fact (Root Discrepancy 4 — Untracked Snapshot Drift from Engineering Remediation & Prior Runs)**: `final_closure_audit`, `governance_reconciliation`, and `final_completion` are untracked packages whose manifests snapshot hashes of `PM03_C10_ADJUDICATION_MANIFEST.json`, `QUARANTINE_DISPOSITION_MANIFEST.json`, `scripts/validate_phase5_closure_package.py`, `tests/test_dashboard.py`, and `tests/test_phase5_closure_package.py` from before Prompt 2's engineering fixes (and before closure manifest drift).
- **Test observation**: All 7 tests are read-only when executed today and mutated **0** files during this investigation.

## Unresolved Questions & Decisions Requiring Human Authorization

1. **Historical `e5ed00f1...` pin**: Research lead / artifact custodian must authorize whether `ARTIFACT_PROVENANCE_REGISTER.csv` and `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json` should be reconciled to `531d8f51a55e...` (committed `a66318c` LF) or `15884cd47548...` (CRLF), or retained as a documented historical exception.
2. **Uncommitted `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`**: Custodian must decide whether to restore to `b481e38a` (`10d5e58e...`) / `HEAD` (`1f7478f0...`) or formally re-baseline for the current `experiments/pm_runner.py`.
3. **`PHASE_5_CLOSURE_PACKAGE_MANIFEST.json` working-tree mutation**: Custodian authorization required before restoring from `HEAD` (`fd89fca4...` / `398c6610...`).
4. **Untracked Phase 5 snapshot packages (`final_closure_audit`, `governance_reconciliation`, `final_completion`)**: Should only be rebuilt by an authorized custodian after upstream provenance and engineering changes are finalized.
