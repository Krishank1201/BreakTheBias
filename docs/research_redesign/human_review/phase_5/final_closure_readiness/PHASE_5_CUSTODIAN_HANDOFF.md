# Human Handoff Package B — Artifact Custodian (`PROV-001`–`PROV-003`)

## Exact Requested Decisions
1. **`PROV-001`**: `PHASE_5_FINAL_COMPLETION_AUDIT.md` — closure pin `e5ed00f1...` (`6,449` B) vs. `HEAD`/worktree `531d8f51...` (`6,448` B, blob `f201d4db...`). Choose Option A (additive exception note) or Option B (external backup recovery).
2. **`PROV-002`**: `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json` — select authoritative closure dependency version among `b481e38a` (`10d5e58e...`), `HEAD` `eeb1825` (`1f7478f0...`), and current worktree (`417778c2...`); preserve all 3 hashes.
3. **`PROV-003`**: Batch 1 runtime runner binding — accept documented `PARTIAL` reproducibility limitation or supply verified external runtime logs.

## Authority, Dependencies & Submission Location
- **Decision authority**: Artifact Custodian + Research Lead.
- **Dependencies**: `NONE` (can execute immediately in parallel).
- **Source packet**: `remediation_round_1/PHASE_5_PROVENANCE_RECONCILIATION_PROPOSALS.md`.
- **Submission location**: `decision_intake/PHASE_5_PROVENANCE_CUSTODIAN_DECISION_REGISTER.csv`.
- **Verification procedure**: Verify cited Git blob IDs / SHA-256 digests before moving status from `RESPONSE_RECEIVED` → `VERIFIED` → `APPROVED`.
