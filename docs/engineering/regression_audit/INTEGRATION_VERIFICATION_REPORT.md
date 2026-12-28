# Integration Verification Report

All checks here were read-only and offline. Live execution tests used fake or mocked providers; no provider credentials or real network calls were used.

| Area | Verification | Result |
|---|---|---|
| Dashboard sections | Rendered research dashboard and checked section IDs for Overview, Candidate Evaluation, Evidence Explorer, Stress Testing, Cross-Model Comparison, Experiment Orchestration, Research Analytics, and Provenance Explorer | 8/8 present |
| Dashboard regression | `tests/test_dashboard.py`, including API contract, search/filter, malformed/missing sources, unknown routes, unsupported methods and read-only protections | Passed |
| Synthetic PM data | Existing PM asset validators; all candidates cover all eight PM criteria | 6 distinct candidates; 24 evidence records; 8 criteria |
| PM design assets | Existing validators | 10 conditions; 6 valid tournament permutations |
| Eligible/human-review records | Dashboard state and Phase 5 package validators | 25 eligible executions; 200 criterion records |
| Quarantine separation | Forensic, adjudication and packet validators | 34 quarantined executions; 101 issues; eligible overlap 0; human decisions 0; eligibility changes 0 |
| Stress testing | Persisted suite and offline stress tests | 13 definitions; each `NOT_EXECUTED`; `execution_authorized=false` |
| Cross-model | Comparison registry and registry validator | `PROPOSED_NOT_EXECUTED`; no comparisons executed; `execution_authorized=false` |
| Orchestration | Workflow registry and orchestration/auth tests | 5 workflow types; all `BLOCKED`; provider calls disallowed |
| Provenance | Dashboard provenance view | 0 records marked `VERIFIED`; hashes are not represented as verified provenance |
| Authorization | Shared Phase 7 gate and authorization regression tests | Direct gate blocks; test adapters/clients are not invoked on blocked routes |
| Governance states | Dashboard state, governance and readiness validators | Phase 5 `OPEN`; Phase 6 `PREPARATION_ONLY`; Phase 7 `UNAUTHORIZED`; `execution_authorized=false` |

The 140-test focused command passed. The full test suite's single failure remains separately classified as the pre-existing historical manifest/hash mismatch. This integration report does not imply Phase 5 closure or research execution approval.
