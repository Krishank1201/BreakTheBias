# Reproducibility and Provenance Audit

## Implementation checks

The new reproducibility utilities record canonical configuration hashes, candidate/rubric/condition input hashes, evidence input hashes, exact prompt snapshots and hashes, Git revision/branch/dirty-worktree indicator, software/runner version, repeat identifiers, execution/output records, and redacted secret-bearing fields. Successful duplicate execution IDs are rejected. The verification CLI reads manifests and validates input, prompt archive, and output hashes without executing a model.

The audit additionally fixed prompt-archive path traversal: execution identifiers are constrained to safe bounded names; repeat indices must be positive integers; archive paths must remain below the snapshot root; symlinks are rejected; archive creation is exclusive and idempotent only for identical bytes. Manifest input paths must resolve inside the repository root.

Regression tests cover unsafe identifiers, absolute/out-of-root paths, immutable archive behavior, repeated-success prevention, hash verification, and corruption detection. The final focused suite passed 120 tests with one symlink-permission skip.

## Record classification

1. **New records with complete declared provenance:** the reproducibility format and disposable mock fixture include the required software, configuration, input, prompt, and hash fields. A disposable fixture was verified by the CLI as `VERIFIED`; it is not an empirical research record.
2. **Historical records with partial provenance:** records may contain outputs and some input metadata but lack an execution-bound runner revision/hash. Hash fields alone do not prove complete provenance.
3. **Records whose exact runtime provenance cannot be established:** Batch 1 does not bind each execution to the exact runner revision/hash. Do not claim complete per-execution runtime provenance for Batch 1. The current uncommitted Reviewer 4 manifest edit also has no Git-established author or rationale.

The dashboard currently reports zero provenance records as `VERIFIED`; this is intentionally conservative and avoids treating hash presence as verification.

## Historical chain and unresolved status

- The original Reviewer 4 runner is recoverable from Git commit `175c0fc7…`; its CRLF rendering matches the historical manifest hash prefix `37695065…` and size 22,583 bytes.
- The closure expects Reviewer 4 manifest hash prefix `10d5e58e…`, size 3,741 bytes, matching the CRLF checkout bytes of the committed Reviewer 4 manifest. Its Git-stored LF form has hash prefix `572a7a35…`, size 3,633 bytes.
- The current worktree Reviewer 4 manifest is an uncommitted edit pinning a later runner version; Git does not establish who made it or why.
- Current Reviewer 4, Reviewer 3, C08, and Phase 5 closure validation failures remain unresolved pending artifact-custodian/research-lead review.

No historical manifests, review submissions, Batch 1 outputs, or closure status were changed. See the [provenance reconciliation investigation](../../research_redesign/governance/provenance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md) and [decision brief](../../research_redesign/governance/provenance_reconciliation/PROVENANCE_RECONCILIATION_DECISION_BRIEF.md).
