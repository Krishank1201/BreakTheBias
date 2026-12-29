# Round 3 — Regression Test Report

| Suite | Selected | Excluded | Result | Duration | Exit Code | Protected Artifacts |
|---|---:|---:|---|---:|---:|---|
| Engineering (`--mode engineering`) | `35` | `20` (`HISTORICAL_PROVENANCE`) | **`263 passed, 1 skipped, 0 failed`** | `13.18s` | **`0`** | `unchanged: true` |
| Governance (`--mode governance`) | `5` | `50` | **`34 passed, 0 skipped, 0 failed`** | `4.20s` | **`0`** | `unchanged: true` |
| Audit Log Isolation (`tests/test_audit_log_isolation.py`) | `1` | — | **`1 passed`** (included above) | `0.22s` | **`0`** | Production log unchanged |

- **Production audit log (`results/audit/live_execution_attempts.jsonl`)**: SHA-256 **`eeea90b08452cec99177562273b8f2be7fe320be30fdc356bfd41abe903a4051`** (`AUDIT_LOG_UNCHANGED=TRUE`).
- **Historical provenance suite (`20` excluded files)**: **`BLOCKED`** (expected pending Phase 5 human decisions).
- Zero regressions; **+1 new passing test** (`test_research_dashboard_accessibility_and_duplicate_submit_guards`).
