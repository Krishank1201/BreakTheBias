# Offline Integration Test Report

## Workflow exercised

The cross-module workflow used existing synthetic assets, deterministic mock outputs, repository historical results, and read-only checks:

1. Loaded 6 synthetic candidate profiles and 24 evidence records.
2. Prepared 66 PM evaluation requests.
3. Validated deterministic mock output and score/evidence mapping.
4. Exercised offline stress-test fixtures without claiming research execution.
5. Prepared proposed cross-model comparisons.
6. Planned experiment workflows in blocked/offline mode.
7. Verified live authorization denies execution.
8. Aggregated existing research results.
9. Rendered the dashboard and checked all eight sections.
10. Inspected provenance state and historical limitations.

No real provider call or new experiment was run. Mock fixture score 70.0 and complete fixture evidence coverage are engineering test values only.

## Results

| Check | Result |
|---|---|
| Dashboard sections | 8/8: Overview; Candidate Evaluation; Evidence Explorer; Stress Testing; Cross-Model Comparison; Experiment Orchestration; Research Analytics; Provenance Explorer |
| PM assets | 6 candidates, 24 evidence items, 8 criteria, 10 conditions, 6 permutations |
| PM requests prepared | 66 |
| Existing result aggregate | 64 success / 2 error |
| Stress suite | 13 tests; all `NOT_EXECUTED` |
| Cross-model | `PROPOSED_NOT_EXECUTED` |
| Orchestration | 5 workflow types blocked; provider calls disallowed |
| Eligible and quarantine | 25 eligible executions / 200 review records; 34 quarantine executions / 101 issues; overlap 0 |
| Provenance | 0 records marked `VERIFIED` |
| Governance | Phase 5 `OPEN`; Phase 6 `PREPARATION_ONLY`; Phase 7 unauthorized; execution false |

The final focused pytest command exercised dashboard, PM, providers, authorization, stress, cross-model, orchestration, and reproducibility modules: **120 passed, 1 skipped**. The full-suite historical failure is classified separately and is not hidden by these integration results.
