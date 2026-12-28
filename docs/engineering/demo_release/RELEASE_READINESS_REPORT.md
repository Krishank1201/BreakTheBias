# Release Readiness Report

## Decision

**`DEMO_READY_WITH_LIMITATIONS` — controlled offline engineering walkthrough only.**

The interface and local read-only data path completed a fresh startup and browser walkthrough. This does not certify the declared Python minimum, clean-environment installation, research integrity, model outputs, or live execution.

## Fresh-start verification

| Check | Result |
|---|---|
| Old local listener | No listener on port 8501 before startup |
| New process | Started from repository root with `python dashboard/app.py --mode research --repo-root . --port 8502` |
| Runtime | Python 3.10.11; below declared `>=3.11` |
| Local HTTP | `http://127.0.0.1:8502/` returned HTTP 200, HTML content type, 839,072 UTF-8 bytes |
| Navigation | 8/8 section links point to an existing section anchor |
| Candidate/evidence view | 6 candidate cards, 24 evidence rows; PM01 filtering selected one profile |
| Recorded evaluation detail | PM01 C01 showed stored score 82.5, recommendation `ADVANCE`, and 8 criterion rows with evidence references |
| Filter/empty state | Candidate PM01 + condition C01 returned one execution; unmatched evidence search showed a clear no-match state |
| Stress and workflow states | 13 `NOT_EXECUTED` definitions; 5 workflows blocked; provider calls disabled |
| Cross-model | Registry `PROPOSED_NOT_EXECUTED`; zero comparison records/results |
| Browser console/network | No page errors, console errors, HTTP responses >=400, or external requests after reload |
| Mobile layout | Browser viewport `innerWidth=375`; document width 360 CSS px with a 360px content viewport; no horizontal overflow |
| Shutdown | Stopped the identified server PID; port 8502 had no listener afterward |

Dashboard tests additionally cover malformed/missing inputs, API error envelopes, read-only behavior, route/method errors, and authorization protection. Browser rendering of each malformed-data case was not repeated; those cases were validated by the test suite.

## Test and governance results

- Full suite: **236 passed, 1 failed, 1 skipped** (238 collected), `python -m pytest -q` in an isolated copy. The sole failure is `Phase5ClosurePackageTests.test_source_artifacts_unchanged`, caused by the current Reviewer 4 manifest hash/size mismatch.
- Dashboard and authorization tests: **40 passed**.
- Protected governance run: research governance audit PASS; quarantine forensic PASS with human disposition pending; quarantine adjudication PASS preparation-only; quarantine packet validator PASS; Phase 6 validator exit 0.
- Reviewer 4, Reviewer 3, Phase 5 closure, and C08 validators: **4 failures**, each tied to existing runner/manifest integrity mismatches.
- Phase 7 readiness: exit 2, blocked because Phase 5 forensic source and Phase 6 human ground truth are not authenticated; `execution_authorized=false`.
- The governance run suppressed `Path.write_text` outputs under protected roots and confirmed the protected-file hash snapshot was unchanged.
- Python 3.13.2 compilation passed in the previous final security audit; Python 3.13 dashboard import currently fails because `groq` is absent. The dependency installation issue remains unresolved.
- `git diff --check` and release manifest/hash validation are recorded in `RELEASE_MANIFEST.json`.

## Remaining release blockers

1. No test run on a supported Python runtime with dependencies installed; current fresh-start proof uses Python 3.10.11.
2. One full-suite historical hash failure and four historical validator failures remain.
3. Reviewer 4 manifest authorship/rationale and the exact historic reconciliation remain pending custodian/research-lead decision.
4. Batch 1 per-execution runtime provenance is incomplete.
5. Dashboard is unauthenticated; keep it loopback-only.
6. No lockfile or production/shared-host verification.

These are not remediated by creating the demo docs. The audit reports and prior release checklist are preserved; this report records the latest Sprint 4 evidence.

## Freeze and exact release state

Feature development is frozen for this handover. No source, dependency, candidate, review, quarantine, historical result, or authorization change was made during Sprint 4. Only release documentation was added. No commit, tag, or push was created.

- Branch: `main`
- HEAD: `db5597d1695364e2c633113dde7c228a08701f1a`
- Ahead/behind `origin/main`: 1/0
- Worktree: dirty, with pre-existing changes preserved plus the new `docs/engineering/demo_release/` deliverables
- Project version: `0.1.0`

The release manifest identifies hashes for this exact working tree. It is not a clean or immutable tagged release.

## Claims allowed in the demo

The demo may claim that the prototype can browse/filter existing repository data, display six synthetic profiles and synthetic evidence, show stored criterion/score/recommendation output with traceability, distinguish eligible and quarantined records, expose stress/comparison/workflow status, and block live execution in the current state.

It must not claim new model evaluation, stress-test results, cross-model results, independent human validation, complete Batch 1 provenance, Phase 5 closure, publication readiness, or authorization for research.
