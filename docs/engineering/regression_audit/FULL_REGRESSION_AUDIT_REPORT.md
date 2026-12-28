# Full Regression Audit Report

## Scope and method

Sprint 2 audited the current `main` worktree without discarding or rewriting pre-existing changes. The full pytest suite ran from an isolated copy of the current worktree because tests and validators can rewrite package manifests. Validators were run through a write-guarded Python harness: calls to `Path.write_text` targeting the protected research trees were suppressed. A before/after SHA-256 snapshot of 189 protected files showed **zero changes**.

No live provider was called and no experiment was executed. No engineering code fix was made during this audit; the existing dashboard hardening and live-authorization changes were exercised by tests and integration checks.

## Test totals

| Run | Result |
|---|---:|
| Full suite, `python -m pytest -q` in the isolated copy | 222 passed, 1 failed, 0 skipped; exit 1 |
| Focused subsystem/governance suite | 140 passed; exit 0 |
| Total full-suite collection | 223 tests |

The only full-suite failure is `Phase5ClosurePackageTests.test_source_artifacts_unchanged`. It reports that the Reviewer 4 SHA-256 manifest has a source hash/size mismatch. This is the known, unresolved historical provenance mismatch, not a new dashboard or execution-authorization regression. The Reviewer 4/Reviewer 3 and C08 validators also report the existing `experiments/pm_runner.py` hash/size mismatch; the closure validator detects the dependent Reviewer 4 manifest mismatch. No manifest was regenerated or forced to PASS.

The environment is Python 3.10.11 (`C:\Program Files\Python310\python.exe`), while `pyproject.toml` requires Python `>=3.11`. Results are useful but do not certify the supported Python minimum; rerun the suite on Python 3.11+ before release.

## Validator outcomes

- **PASS:** research governance audit (`execution_authorized=false`), Phase 6 preparation, quarantine forensic package (`PASS_WITH_HUMAN_DISPOSITION_PENDING`), quarantine adjudication (`PASS_PREPARATION_ONLY`), adjudication quarantine packets, research paper (`PASS_DRAFT_NOT_PUBLICATION_READY`), literature review (`PASS_SOURCE_VERIFIED_CORE_SET`), and critical review.
- **FAIL — historical source integrity:** Reviewer 4, Reviewer 3, Phase 5 closure, and Phase 5 C08 reference mapping. Each failure points to the existing runner hash/size mismatch or the dependent Reviewer 4 manifest hash/size mismatch.
- **BLOCKED as intended:** Phase 7 readiness exits 2 and reports missing research prerequisites, proposed experiment configuration, and `execution_authorized=false`.
- There is no dedicated provenance-reconciliation CLI validator. Provenance-related test coverage and the governance audit were run; the unresolved relationships remain documented rather than altered.

Exact commands, exit codes, result classifications, and write-suppression notes are in [TEST_EXECUTION_MATRIX.csv](./TEST_EXECUTION_MATRIX.csv). Failure classification is in [FAILURE_CLASSIFICATION_REGISTER.csv](./FAILURE_CLASSIFICATION_REGISTER.csv).

## Integration and authorization

- Dashboard rendering includes all eight sections: Overview, Candidate Evaluation, Evidence Explorer, Stress Testing, Cross-Model Comparison, Experiment Orchestration, Research Analytics, and Provenance Explorer.
- PM assets validate as 6 distinct candidate profiles, 24 evidence records, 8 rubric criteria, 10 conditions, and 6 tournament permutations. Every candidate maps evidence to all 8 criteria.
- The dashboard reports 25 eligible executions / 200 criterion records and 34 quarantined executions / 101 issues. Quarantine validators report zero overlap with the eligible 200 and zero completed human decisions or eligibility changes.
- All 13 stress tests remain `NOT_EXECUTED`; the suite is unauthorized.
- Cross-model comparisons remain `PROPOSED_NOT_EXECUTED`; orchestration remains offline-only with 5 workflow types blocked and provider calls disallowed.
- Provenance records have zero `VERIFIED` entries; hash presence is not treated as verification.
- Current state is Phase 5 `OPEN`, Phase 6 `PREPARATION_ONLY`, Phase 7 `UNAUTHORIZED`, and `execution_authorized=false`. A direct call to the shared Phase 7 gate blocks as expected. Authorization regression tests use fake/mocked providers and confirm blocked calls do not reach provider adapters or clients.

See [INTEGRATION_VERIFICATION_REPORT.md](./INTEGRATION_VERIFICATION_REPORT.md) for assertions and [FINAL_ENGINEERING_RISK_REGISTER.md](./FINAL_ENGINEERING_RISK_REGISTER.md) for outstanding risks.

## Historical integrity and changes

The audit did not edit candidate profiles, eligible results, quarantine records, human submissions, historical manifests, or authorization state. The original worktree's protected-file snapshot remained byte-for-byte unchanged during validation. Known hash discrepancies are still pending provenance review and artifact-custodian disposition.

There were **zero new implementation fixes** during Sprint 2. Existing uncommitted dashboard/auth changes and earlier engineering documentation were preserved. `git diff --check` exited 0 both before and after the audit deliverables were added.

## Demo-readiness

**Offline engineering demo: conditionally ready.** The dashboard and offline planning/reporting paths pass focused regression and integration checks. **Research execution or results demo: not ready/unauthorized.** Phase 7 is blocked, stress tests are unexecuted, cross-model comparisons are proposed only, provenance has unresolved historical mismatches, and the test environment is below the project's declared Python minimum. Do not present this audit as research approval or Phase 5 closure.

## Git state at audit

Branch `main` was one commit ahead of `origin/main`. Existing modifications were preserved:

- Modified: `dashboard/app.py`; six files under `docs/engineering/final_audit/`; the Reviewer 4 SHA-256 manifest; `experiments/baseline_runner.py`, `experiments/cross_model/standard_interface.py`, `experiments/pm_runner.py`, `experiments/stress_testing/execution.py`; `providers/gemini_provider.py`, `providers/groq_provider.py`; and `tests/test_dashboard.py`, `tests/test_pm_pipeline.py`, `tests/test_providers.py`, `tests/test_round_01_pipeline.py`.
- Previously untracked: four dashboard-hardening documents and six provenance-reconciliation documents.
- Added for this audit: the seven files in `docs/engineering/regression_audit/`.

No commit or push was made.
