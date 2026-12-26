# Roadmap and Phase 7 Engineering Implementation Report

**Date:** 2026-12-26
**Repository:** `C:\Users\Admin\Downloads\BreakTheBias-Git`
**Branch:** `main`
**Remote:** `origin https://github.com/Krishank1201/BreakTheBias.git`

## 1. Baseline Git state

At the start of this task, the checkout was the expected repository on `main`. The working tree already had tracked changes in `experiments/pm_runner.py`, `providers/__init__.py`, and `tests/test_pm_pipeline.py`, plus the untracked Phase 7E history report and the prior safe-development progress report. Those changes and reports were preserved and extended where needed; nothing was committed or pushed.

No central `ROADMAP.md` or Phase 7 proposal/configuration was present in this checkout. Phase 7 scope was taken only from the current task and prior user-provided proposed design details. The approved Phase 5 forensic report and Phase 6 human ground-truth reference remain missing or unauthenticated, as recorded in the existing Phase 7E source-recovery report.

## 2. Roadmap and architecture reviewed

Reviewed the README and project setup, Phase 1 research design, Phase 2 PM asset report, Phase 3A implementation report, Phase 3B pilot plan and corrected report, Phase 3C authority follow-up report, Phase 3D readiness report, Batch 1 readiness and results reports, PM role specification, PM reviewer handbook, PM rubric, PM candidate profiles, PM condition definitions, and the existing manifest validator and human-reference gate.

The application is a Python research pipeline with JSON candidate/rubric/condition assets, PM and baseline runners, provider adapters, a dashboard data layer, and pytest coverage. Existing PM score and coverage behavior uses eight criteria, nullable 0-20 raw scores, criterion weights from the current rubric, and separate evidence statuses. No established rule requires integer-only scores; the implementation retains the existing numeric 0-20 contract.

## 3. Application improvements implemented

### Implemented: criterion-level evidence-reference checks

`experiments/pm_runner.py` previously verified that evidence IDs belonged to the candidate but did not verify that an evidence item was mapped to the criterion being scored. The runner now builds a criterion-to-evidence map from the candidate profile and rejects cross-criterion references. Candidate-wide ID checking remains in place for unknown and wrong-candidate IDs.

The mocked PM runner tests now cite evidence mapped to each criterion, with a regression test for an existing but criterion-ineligible reference.

### Implemented: provider-neutral imports

`providers/__init__.py` now imports provider SDK adapters only when that adapter is requested. Lazy attribute access preserves the existing `GroqProvider` and `GeminiProvider` package attributes. Mocked or provider-neutral code can load without importing the absent Groq SDK.

## 4. Phase 7 engineering components implemented

### Implemented: proposed versioned configuration

`experiments/pm_phase7/config.proposed.v1.json` describes `BTB-PM-PHASE7-AR01`, synthetic benchmark candidate PM05, target PM05-E2, the existing PM-C1 through PM-C8 identifiers, A0-A3 transformation types, and two repetitions per condition. The configuration is explicitly `proposed_not_approved`; its research prerequisites say Phase 5 and Phase 6 are missing/unauthenticated, execution is unauthorized, and results are unavailable.

The PM05 profile check confirms PM05-E2 maps exclusively to PM-C8. No PM05 criterion score, expected score, or human reference score was added.

### Implemented: deterministic condition and evidence validation

`experiments/phase7_engineering.py`:

- Validates configuration identity, version, ordered condition set, target item, criterion IDs, repetitions, and blocked status.
- Copies the profile before transformation. A0 preserves the evidence list; A1 changes target attribution only; A2 makes that same attribution ambiguous and creates two deterministic derivative copies with the same description, source link, and non-independent provenance.
- Confirms all existing non-target evidence objects remain equal across A0-A2 and that derivative descriptions add no new text.
- Refuses to materialize A3 unless an independent source record is supplied with separate identifiers, an explicit source reference and independence basis, authentication asserted by the caller, and a contradictory attribution claim. No such source is present in the repository, so A3 is not materialized in normal readiness checks.
- Builds a provenance graph with derived-from and contradiction edges and rejects missing parents and derivative cycles.

These checks compare the in-memory evidence objects and preserve their values. They do not claim raw source-file byte preservation after JSON parsing/serialization.

### Implemented: output, manifest, and overwrite safeguards

The Phase 7 output validator requires the exact eight criterion IDs, finite nullable 0-20 numeric scores, allowed evidence statuses, non-empty rationales, criterion-eligible evidence references, and a valid recommendation with reason. It rejects fields that would label values as approved human ground truth. It does not calculate or assert proposed ground-truth scores.

The design-only manifest builder creates eight unique in-memory records (A0-A3 x repetitions 1-2), binds each to a SHA-256 configuration fingerprint, and marks each record blocked. Fingerprint validation detects configuration/version drift. A separate writer uses exclusive file creation and refuses to overwrite an existing manifest.

### Implemented: user-facing readiness check

Run:

```powershell
python scripts/check_phase7_readiness.py
```

The command reports engineering configuration validation, proposed status, missing Phase 5/6 prerequisites, unauthorized execution, and unavailable results. It exits with code 2 while blocked. It does not call a model or API.

## 5. Files created and modified

### Modified

- `experiments/pm_runner.py`
- `providers/__init__.py`
- `tests/test_pm_pipeline.py`

### Created

- `experiments/phase7_engineering.py`
- `experiments/pm_phase7/config.proposed.v1.json`
- `scripts/check_phase7_readiness.py`
- `tests/test_phase7_engineering.py`
- `docs/research_redesign/ROADMAP_AND_PHASE7_IMPLEMENTATION_REPORT.md` (this report)

### Preserved from the pre-existing working tree

- `docs/research_redesign/PHASE_7E_GIT_HISTORY_RECOVERY_REPORT.md`
- `docs/research_redesign/SAFE_DEVELOPMENT_PROGRESS_REPORT.md`

No candidate profile, rubric, C01-C10 condition, legacy manifest, historical pilot/Batch 1/Phase 3C result, or result export was modified.

## 6. Tests and verification

- AST parsing passed for six changed/new Python source and test files.
- `git diff --check` passed.
- The readiness CLI printed the expected blocked state and returned exit code 2.
- The default pytest command's apparent shutdown hang was traced to pytest's cache provider. At session finish, it tried to create a temporary `pytest-cache-files-*` directory under the repository root before creating `.pytest_cache`; that temporary-directory creation stalled under the current filesystem permissions. Disabling only the cache provider avoids the write and lets pytest exit normally.
- Focused command: `python -m pytest -q -p no:cacheprovider tests/test_phase7_engineering.py tests/test_pm_pipeline.py tests/test_pm_assets.py`. Result: **23 passed in 1.07s**, exit code 0. This includes all new Phase 7 tests and PM regression tests.
- A `py_compile` attempt could not write to the existing `experiments/__pycache__` directory due to an access-denied error; AST parsing was used as the no-write syntax check.
- The full test suite was not run. The environment lacks the declared Groq SDK, and `tests/test_dataset_migration.py` calls a migration writer against repository-level proposed-data/result paths. Those tests need an isolated copy or verified safe write targets before a full-suite run.

No live provider/model requests were made. The mocked PM tests and synthetic unit fixtures did not execute Phase 7 or create experimental results.

## 7. Remaining limitations

- The project checkout does not include the proposed Phase 7 assets that existed in a different checkout. This implementation adds a proposed technical configuration from the user-provided condition concepts; it does not claim approved research design.
- A3 still lacks authenticated independent source material and cannot be created from current project evidence. The unit test uses an explicitly synthetic mechanics fixture only.
- The Phase 5 and Phase 6 approved sources remain unavailable or unauthenticated. The current readiness configuration cannot authorize execution.
- The new readiness command is available in the CLI; the existing dashboard has not been changed to display Phase 7 status.
- The default pytest cache-provider path remains unusable in this checkout; use `-p no:cacheprovider` for runs here. The full suite remains unverified because the local environment lacks the declared Groq SDK and some existing tests write repository-level proposed-data/result paths.

## 8. Readiness and authorization

**Engineering implementation:** Implemented and reviewable.
**Proposed configuration/schema:** Structurally validated; still proposed and not approved.
**Research prerequisites:** Missing or unauthenticated.
**Experiment execution:** Not authorized and not implemented by these changes.
**Research results:** Not available.

Phase 7 research execution is not authorized. No API request, eight-call run, Batch 1 request, or research result generation occurred. Synthetic fixtures are test data only and no Phase 5/6 findings or Phase 7 scores were invented or approved.

## 9. Recommended next steps

1. Diagnose the pytest process shutdown and run the suite in an environment containing the declared SDK dependencies. Isolate tests that write repository-level proposed outputs.
2. Recover and authenticate the approved Phase 5 forensic report and Phase 6 human ground-truth reference before research reconciliation.
3. Resolve A3's source material and provenance from authenticated evidence before finalizing that condition.
4. Have a teammate review the design-only transforms, provenance checks, and execution gate. Keep the research gate closed until the approvals are authenticated and a separate execution authorization is provided.
