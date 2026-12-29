# Remediation Round — Test and Regression Report

| Suite | Selected | Excluded | Result | Duration | Exit Code | Protected Artifacts |
|---|---:|---:|---|---:|---:|---|
| Engineering (`--mode engineering`) | `35` | `20` (`HISTORICAL_PROVENANCE`) | **`262 passed, 1 skipped, 0 failed`** | `14.00s` | **`0`** | `unchanged: true` |
| Governance (`--mode governance`) | `5` | `50` | **`34 passed, 0 skipped, 0 failed`** | `4.59s` | **`0`** | `unchanged: true` |
| Audit Log Isolation (`tests/test_audit_log_isolation.py`) | `1` | — | **`1 passed`** (also included in both suites above) | `0.22s` | **`0`** | Production log unchanged |
| Advisory Reasoning Review Validation | `7` checks | — | **`7 / 7 PASS`** | — | **`0`** | `advisory_reviews/` & `advisory_quality_audit/` untouched |

## Cryptographic Proof of Audit Log Isolation
- **`results/audit/live_execution_attempts.jsonl` BEFORE full suite**: `100,310` bytes, `234` lines, SHA-256 `eeea90b08452cec99177562273b8f2be7fe320be30fdc356bfd41abe903a4051`
- **`results/audit/live_execution_attempts.jsonl` AFTER full suite**: **`100,310` bytes, `234` lines, SHA-256 `eeea90b08452cec99177562273b8f2be7fe320be30fdc356bfd41abe903a4051`**
- **Result**: **`VERIFIED_UNCHANGED`** (zero bytes appended by pytest).
