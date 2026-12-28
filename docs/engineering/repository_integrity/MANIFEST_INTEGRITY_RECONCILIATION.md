# Manifest Integrity Reconciliation

## Scope

Read-only verification of the five primary governance and Phase 5 manifest/audit artifacts without modifying or regenerating any historical manifest:

1. `docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`
2. `docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`
3. `docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md`
4. `docs/research_redesign/governance/RESEARCH_GOVERNANCE_MANIFEST.json` (and `ARTIFACT_PROVENANCE_REGISTER.csv`)
5. `docs/research_redesign/phase_5/final_completion/PHASE_5_FINAL_COMPLETION_MANIFEST.json`

## Findings

### 1. `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`
- **Status**: **Uncommitted working-tree modification** (`git status`: `M`).
- **Classification**: **Genuine content change + CRLF line-ending difference**.
- **Detail**: Relative to committed `HEAD` (`eeb18250` / `b481e38a`, LF blob `c9b04cab...`, LF SHA-256 `572a7a35...`, CRLF SHA-256 `10d5e58e...`), the working-tree copy updated `source_artifacts` for `experiments/pm_runner.py` from `3224842e...` (`23,842` bytes) / `37695065...` (`22,583` bytes) to `0462ec7c9cc13cbf08770c5306571cadf06e9c20c4ebc0d5a08ce35bc3b29ec8` (`24,601` bytes).
- Against the current working tree, all 7 `package_files` and all 8 `source_artifacts` match their recorded hashes, but this uncommitted edit breaks the upstream pin in `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`.

### 2. `PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`
- **Status**: **2 source-artifact mismatches** when validated against the current working tree (`test_phase5_closure_package.py::test_source_artifacts_unchanged` **FAILS**).
- **Discrepancy A (`INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`)**:
  - Expected: `10d5e58e5335f1fdc4c75af063f00232134dee97b20146324beb2c9696993bcf` (CRLF rendering of committed `b481e38a` manifest).
  - Actual WT: `417778c288e7...` (CRLF) / `34651460a93d...` (LF).
  - Cause: **Genuine uncommitted modification** to `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`.
- **Discrepancy B (`PHASE_5_FINAL_COMPLETION_AUDIT.md`)**:
  - Expected: `e5ed00f1864afb4af1a22fe...` (historical version referenced by closure package).
  - Actual WT: `531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb` (`6,448` LF bytes, identical to `HEAD` blob from `a66318c`).
  - Cause: **Historical version / stale hash** (also noted in `PHASE_5_FINAL_COMPLETION_READINESS_REPORT.md`).

### 3. `PHASE_5_FINAL_COMPLETION_AUDIT.md`
- **Status**: `git status` reports `M` on Windows (`core.autocrlf=true`) with **0 diff lines**.
- **Classification**: **Pure line-ending / autocrlf mismatch**. Working-tree bytes are **LF** (`531d8f51a55e...`, `6,448` bytes), byte-identical to its Git blob, whereas Windows `core.autocrlf=true` expects CRLF (`15884cd47548...`, `6,483` bytes).
- **Governance impact**: `scripts/audit_research_governance.py` fails (`hash mismatch: docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md`) because the governance register pins the historical hash rather than `531d8f51a55e...`.

### 4. `RESEARCH_GOVERNANCE_MANIFEST.json` / Governance Provenance Register
- **Status**: `tests/test_research_governance.py` **FAILS** on 2 tests (`test_governance_audit_and_artifact_hashes`, `test_manifest_determinism_and_artifact_hashes`) solely due to `PHASE_5_FINAL_COMPLETION_AUDIT.md` hash mismatch.

### 5. `PHASE_5_FINAL_COMPLETION_MANIFEST.json` (untracked)
- **Status**: All **14 `package_files`** and **320 `source_artifacts`** match the current working tree (`0` mismatches).

## Governance Preservation

No historical manifest was regenerated, patched, or forced to PASS. All discrepancies are preserved for explicit custodian/research-lead disposition.
