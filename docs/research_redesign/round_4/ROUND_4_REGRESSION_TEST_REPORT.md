# Round 4 — Regression Test Report

| Suite | Selected | Excluded | Result | Duration | Exit Code | Protected Artifacts |
|---|---:|---:|---|---:|---:|---|
| Engineering (`--mode engineering`) | `36` | `20` (`HISTORICAL_PROVENANCE`) | **`270 passed, 1 skipped, 0 failed`** | `13.87s` | **`0`** | `unchanged: true` |
| Governance (`--mode governance`) | `5` | `51` | **`34 passed, 0 skipped, 0 failed`** | `10.31s` | **`0`** | `unchanged: true` |

- **New Round 4 test file**: `tests/test_research_intelligence.py` (`7` passed).
- **Production audit log (`results/audit/live_execution_attempts.jsonl`)**: SHA-256 unchanged (`eeea90b08452cec99177562273b8f2be7fe320be30fdc356bfd41abe903a4051`).
- **Historical provenance suite (`20` excluded files)**: **`BLOCKED`** (expected pending Phase 5 human decisions).
