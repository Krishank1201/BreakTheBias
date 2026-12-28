# End-to-End Integration Report

## Assessment

**NOT_DEMO_READY** for a demonstration that may execute work. The current dashboard is demonstrable as a read-only, offline view. The PM live runner and provider adapters now fail closed under the shared Phase 7 gate, but historical package validators still report source-integrity mismatches.

No live provider call, research execution, or human review was performed during this audit. Tests used existing offline fixtures and mock adapters.

## Component flow checked

| Workflow | Evidence and result |
|---|---|
| Candidate evaluation → evidence → result → provenance | PM runner and validator paths are covered by the test suite. Browser displays the 66 recorded PM execution rows, candidate evidence, and 10 PM01 conditions with criterion outputs when present. Historical Batch 1 has 66 prompt hashes, but no input hashes, output hashes, stored prompt snapshots, or Git revisions. |
| Stress registry → perturbation → assertions → report | Offline stress suite tests pass. All 13 registered definitions remain `NOT_EXECUTED`; offline results are not model observations. |
| Registry → standard request → normalization → paired comparison | Cross-model tests pass. Registry contains two proposed models; comparison registry has zero paired comparisons and zero executed comparisons. |
| Workflow → plan → authorization → checkpoint/recovery | Orchestration tests pass and registry is offline-only/blocked. `phase7_readiness()` reports authorization false. Direct PM runner, provider, retry, resume, cross-model, and stress live adapter paths now check the shared gate. |
| Research ingestion → metrics → API → browser | Dashboard tests pass. `/api/research` and `/` returned HTTP 200. Browser showed all eight sections, working candidate/evidence/stress filters, and no page errors. |
| Execution → hashes → verification → provenance view | Provenance view correctly distinguishes missing hashes from available hashes after this audit’s UI correction. Existing records still lack the input/output/Git provenance necessary for full verification. |

## Browser evidence

- Eight navigation links rendered.
- Six candidate profiles and 24 evidence records rendered.
- Selecting PM01 showed 10 execution records and 72 criterion rows; failed executions remained identifiable.
- 13 stress definitions appeared as `NOT_EXECUTED`.
- Two proposed model entries, zero comparisons, five blocked workflow types, and 66 provenance rows rendered.
- Candidate, criterion/evidence, and stress-category filters returned matching rows.
- At 375 CSS pixels, document width was 375 pixels after responsive overflow repair.
- Browser page errors: none on the final reload.
- Execution controls: none.

## Test and validator results

- Last full Python run: **206 passed, 3 failed** across 209 tests. The failures are the Reviewer 4 and Phase 5 closure source-hash dependency mismatch. The current collection is 210 after adding one additional focused-passing authorization regression.
- Focused authorization/component subset: **81 passed**; dashboard suite: **10 passed**.
- `compileall` and core imports: passed.
- `pip check`: no broken requirements.
- Governance audit: passed, execution unauthorized.
- Phase 7 readiness: correctly blocked; exit code 2 is the script’s expected blocked status.
- Against the current worktree, Reviewer 4 validation reports that the current PM runner differs from its historical source pin; closure validation reports that the uncommitted Reviewer 4 manifest differs from its pin. Git history reconstructs the original chain: runner `175c0fc7…` matches the original Reviewer 4 pin, and the closure's `10d5e58e…` hash matches the original Reviewer 4 manifest in CRLF checkout form (its LF Git blob is `572a7a35…`). Quarantine forensic and adjudication validators pass. No historical manifest was regenerated.
- Reviewer 4 package, quarantine, Phase 6 preparation, paper, literature, critical-review, and rubric-clarification validators passed.
- Reproducibility verifier CLI was not run because it requires a manifest argument; reproducibility tests passed.
- `git diff --check`: passed.

## Repairs made

- Added a shared fail-closed authorization boundary for live provider calls, runner callbacks, retry/resume attempts, cross-model and stress live adapters. Blocked attempts are written to a credential-free audit log.
- Dashboard malformed-source errors now use structured JSON responses; unknown API routes return JSON 404. Dashboard binding rejects non-loopback hosts.
- Script-context-safe JSON serialization prevents embedded repository strings from closing the dashboard `<script>` element.
- Provenance now reports raw-response presence separately from output-hash presence; a prompt hash is no longer labelled as verified.
- Candidate Evaluation now exposes recorded criterion scores, evidence statuses/references, rationales, recommendations, and failed/missing outputs.
- Mobile tables are horizontally contained; narrow-screen document overflow was removed.
- The dashboard’s absent-model-registry fallback no longer silently catches all exceptions.

## Integrity and authorization state

- Phase 5 remains `OPEN`; Phase 6 remains `PREPARATION_ONLY`; Phase 7 remains unauthorized; `execution_authorized=false`.
- No live provider calls, research executions, human judgments, or historical research output changes were made.
- The two processed JSON files with machine-specific absolute paths were restored exactly to their tracked versions.
- The Reviewer 4 and closure manifests were not rebuilt. The recorded Reviewer 4 package remains 200 criterion-level rows across 25 eligible executions. The committed historical dependency chain is verified; the current uncommitted Reviewer 4 manifest edit and Batch 1 per-execution runner binding require human review.
