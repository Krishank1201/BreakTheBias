# Provenance Reconciliation Proposals (Non-Mutating)

No historical manifest, hash pin, or protected artifact was modified.

## `PROV-001` — `PHASE_5_FINAL_COMPLETION_AUDIT.md`
- **Mismatch**: Closure/governance pin `e5ed00f1864afb4af1a22fe...` (`6,449` bytes) vs. current `HEAD`/worktree `531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb` (`6,448` bytes, blob `f201d4db...` from `a66318c`).
- **Git recoverability**: `NO` (`e5ed00f1...` not present in local Git).
- **Non-mutating options for Custodian / Research Lead**:
  - Option A: Formally document `e5ed00f1...` as an unrecovered historical snapshot and approve an additive reconciliation note linking `531d8f51...` (without overwriting the original pin).
  - Option B: Supply the original `6,449`-byte file from external backup if available.
- **Accountable Approver**: Artifact Custodian + Research Lead (`STATUS: PENDING`).

## `PROV-002` — `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`
- **Three non-interchangeable versions**:
  1. `b481e38a` (Git blob `c9b04cab...`, CRLF `10d5e58e...`, pins runner `37695065...`).
  2. `HEAD` `eeb1825` (CRLF `1f7478f0...`, pins runner `3224842e...`).
  3. Current uncommitted worktree (`417778c2...`, pins runner `0462ec7c...`).
- **Non-mutating options for Custodian / Research Lead**: Select which version represents the authoritative closure dependency and preserve all three representations in a transition register.
- **Accountable Approver**: Artifact Custodian + Research Lead (`STATUS: PENDING`).

## `PROV-003` — Batch 1 Runtime Runner Binding
- **Mismatch**: Review-packet runner pin (`175c0fc7`, `37695065...`) differs chronologically from Batch 1 commit runner (`a2b6e687`, `2174a8ac...`); no per-execution runtime source binding exists in `executions.jsonl`.
- **Non-mutating proposal**: Explicitly accept this as a documented reproducibility limitation (`PARTIAL`) in Phase 5 acceptance and avoid claiming exact runtime reproduction for Batch 1.
- **Accountable Approver**: Research Lead (`STATUS: PENDING`).
