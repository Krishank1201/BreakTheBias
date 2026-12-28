# Known Limitations and Remaining Work

## Blocking

1. **Historical runtime binding:** Git recovers the Batch 1 commit-associated runner and the original Reviewer 4 runner/package chain, but individual Batch 1 executions do not bind themselves to a runner revision. The current uncommitted Reviewer 4 manifest edit also breaks the closure pin in this worktree; the clean committed closure-to-Reviewer4 dependency is consistent after accounting for LF/CRLF normalization. Research-lead disposition is pending.

## Engineering limitations

- There are no executed cross-model comparisons; the comparison registry is empty.
- All 13 stress cases remain `NOT_EXECUTED`.
- Orchestration registry workflows remain blocked. Offline planning/checkpoint behavior is tested; live scheduling is intentionally not exercised.
- Batch 1 provenance lacks input/output hashes, prompt snapshots, and Git revisions.
- Dashboard data and output are loaded and retained in memory. Synthetic scale testing showed approximately 74 MiB peak memory at 3,300 records.
- Dashboard endpoints expose raw research data without authentication; keep the server loopback-only.
- Live execution is blocked by the shared Phase 7 gate under current settings. Any future live adapter must enforce the same gate at its provider boundary; this remediation is not research approval.
- The stdlib dashboard has no separate frontend lint/build pipeline.
- Legacy and research dashboard implementations coexist.
- No automated screenshot artifact or durable screenshot capture was produced; browser DOM assertions were used.

## Research integrity state

- Phase 5: `OPEN`.
- Phase 6: `PREPARATION_ONLY`.
- Phase 7 readiness: unauthorized; missing Phase 5 forensic source and Phase 6 human ground truth.
- Stress suite `execution_authorized`: `false`.
- Cross-model manifest `execution_authorized`: `false`, provider calls disallowed, zero completed comparisons.
- Workflow registry: `OFFLINE_ONLY`, execution unauthorized.
- H1/H2/H3 are correctly described as three passes by the same person.
- Quarantine is shown separately from the eligible set.
