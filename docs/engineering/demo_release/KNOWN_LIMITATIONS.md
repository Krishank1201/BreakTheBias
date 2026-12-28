# Known Limitations

## Release blockers and constraints

1. **Historical integrity:** the full test suite's single failure is the existing Reviewer 4 manifest hash/size mismatch in the Phase 5 closure source check. Reviewer 4, Reviewer 3, closure, and C08 validators still report historical source/dependent-manifest mismatches. Do not repair these without artifact-custodian/research-lead approval.
2. **Research authorization:** Phase 5 is `OPEN`, Phase 6 is `PREPARATION_ONLY`, Phase 7 is unauthorized, and `execution_authorized=false`. No live provider execution or new experiment is permitted or demonstrated.
3. **Batch 1 provenance:** records do not bind each execution to the exact runner revision/hash. Hash presence does not establish verification.
4. **Runtime support:** `pyproject.toml` requires Python `>=3.11`. The available test runner was Python 3.10.11. Python 3.13.2 was available, but its dashboard import lacked `groq`; installing dependencies failed with a PyPI TLS `DECRYPTION_FAILED_OR_BAD_RECORD_MAC` error. A clean supported-runtime install and test run are not verified.
5. **Full-suite failure:** the current full suite ran 238 tests: 236 passed, 1 failed, and 1 skipped. The failure is historical integrity, not a green release suite.
6. **Dashboard access:** the dashboard has no authentication and includes repository-backed research records. It must remain on loopback and on a trusted local workstation.
7. **Dependency reproducibility:** dependency ranges use lower bounds and no lockfile was found. Resolved dependency versions may vary across environments.
8. **Comparison/stress scope:** the cross-model registry is `PROPOSED_NOT_EXECUTED` and has no comparison records. All 13 stress definitions remain `NOT_EXECUTED`.
9. **Human-review status:** quarantine contains 101 issues across 34 executions and has no completed dispositions; the 200 historical review records are not independent validation by this demo. H1/H2/H3 are repeated passes by the same person.
10. **Deployment/performance:** no shared-network or production deployment was tested. The browser test used an emulated 375px viewport, not a physical mobile device. Memory behavior was not measured in this release smoke test.
11. **Dirty release state:** the repository contains pre-existing tracked and untracked work and is one commit ahead of `origin/main`. This handover identifies an exact commit plus dirty worktree; it is not a clean, immutable release artifact.

## Interpretation limits

- Candidate profiles and evidence displayed are synthetic benchmark material.
- PM evaluation outputs and aggregate counts displayed by the dashboard are existing records, not generated during this demo.
- The example score `82.5` and recommendation `ADVANCE` are shown only as stored output; they are not endorsed as a hiring decision.
- Offline/mock tests prove engineering behavior under their fixtures, not model quality or research results.
- Existing audit documents are point-in-time records. The prior `final_audit/FINAL_DEMO_READINESS_CHECKLIST.md` and pre-remediation architecture note remain unmodified; this Sprint 4 report gives the current, limited offline-demo disposition.
