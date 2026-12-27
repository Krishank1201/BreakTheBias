# Known Limitations and Remaining Work

## Blocking

1. **Artifact integrity:** Reviewer 4 and Phase 5 closure validators report source-hash mismatches. The Reviewer 4 manifest is already dirty, and the closure hash also mismatches the clean tracked Reviewer 4 manifest. Preserve current evidence and resolve through an explicit provenance review.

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
