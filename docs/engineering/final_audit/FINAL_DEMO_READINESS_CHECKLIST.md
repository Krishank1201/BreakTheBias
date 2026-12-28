# Final Demo Readiness Checklist

**Decision: NOT_DEMO_READY** for any demonstration that could execute research or provider calls. A static local read-only walkthrough is technically available but must be described as offline and incomplete.

| Check | Result | Evidence |
|---|---|---|
| Last full Python run | FAIL | 206 passed; 3 failed across 209 tests due to Reviewer 4 / Phase 5 closure manifest dependency mismatches; current collection is 210 after one additional focused-passing test |
| Focused authorization/component tests | PASS | 81 passed; includes runner, provider, orchestration, stress, cross-model, and dashboard checks |
| Dashboard tests | PASS | 10 passed |
| Core imports and compile | PASS | `compileall` and subsystem import smoke test |
| Dependency consistency | PASS | `pip check`: no broken requirements |
| Governance audit | PASS / BLOCKED | 24 approval entries; `execution_authorized=false` |
| Phase 7 readiness | BLOCKED as expected | missing Phase 5 forensic source and Phase 6 human ground truth |
| Phase 5 special validators | MIXED | Against current worktree, Reviewer 4 fails because current `pm_runner.py` differs from its historical source; closure fails because the uncommitted Reviewer 4 manifest differs. Git history recovers the original consistent chain; quarantine forensic/adjudication validators pass. |
| Browser section navigation | PASS | 8 links and 8 sections |
| Browser content | PASS WITH LIMITS | 6 candidates, 24 evidence rows, 13 unexecuted stress cases, 2 proposed models, 0 comparisons, 5 blocked workflow definitions, 66 provenance rows |
| Browser search/filter | PASS | Candidate, criterion/evidence and stress-category filters exercised |
| Mobile viewport | PASS after repair | 375 px viewport; document width 375 px |
| Browser errors | PASS | no page errors on final reload |
| Error/empty-state API behavior | PASS | malformed source returns structured JSON; unknown API routes return JSON 404 |
| Live provider access | BLOCKED AS EXPECTED | Shared Phase 7 gate denies execution; runner, adapters, retries, resume, cross-model, and stress routes are covered by tests |
| Performance | LIMITED | API median ~1.08 s / ~968 KB; 3,300-record synthetic input ~1.97 s / 73.65 MiB peak |
| Historical-data changes | PRESERVED | No historical output or manifest was regenerated; machine-specific paths were restored in both processed JSON files |
| Git whitespace check | PASS | `git diff --check` |

## Exact next steps

1. Have the research lead/artifact custodian decide the disposition of the uncommitted Reviewer 4 manifest edit and accept the limits of per-execution Batch 1 source binding; preserve historical manifests pending that decision.
3. Define whether the dashboard is strictly local-only. If shared access is needed, add an approved authentication/access-control design before binding beyond loopback.
4. Keep any future provider adapter at the shared Phase 7 authorization boundary; do not treat this engineering fix as research approval.
5. Complete missing provenance fields only for future executions; do not reconstruct Batch 1 prompt/input/output hashes.
6. Rerun the full suite and Phase validators from a clean, reviewed worktree, then repeat browser and authorization checks.
