# Remediation Round — Audit Log Mutation Investigation

## 1. Summary
- **File**: `results/audit/live_execution_attempts.jsonl`
- **Observed Git State**: `M results/audit/live_execution_attempts.jsonl` (`+24` appended JSONL lines, lines `209–232`)
- **Action Taken on Existing Records**: **PRESERVED UNTOUCHED.** Zero lines were deleted, truncated, rewritten, or reset.
- **Classification**: **Test-generated `BLOCKED` events** — NOT actual attempted live research executions.

## 2. Evidence From Git Diff
All `24` appended lines share:
- `"authorization_outcome": "BLOCKED"`
- `"blocking_reason": "Phase 7 authorization is absent or required research prerequisites are incomplete."`
- `"execution_id": null`, `"workflow_id": null`
- `"software_revision": "893685ce198e458f8d1593862a4820030f3b4d9d"` (baseline commit `893685c`)
- Requested models: `openai/gpt-oss-20b` (`groq`), `llama-3.1-8b-instant` (`groq`), `gemini-2.5-flash` (`gemini`)

Timestamps map 1-to-1 to our two automated test runs (`task-857` baseline and `task-888` post-implementation):
- `2026-12-29T17:53:16Z` – `17:53:27Z`: `12` lines (`task-857`: `--mode engineering` + `--mode governance`)
- `2026-12-29T17:56:08Z` – `17:56:28Z`: `12` lines (`task-888`: `--mode engineering` + `--mode governance`)

## 3. Root Cause Code Path
- **Writer**: `experiments/live_execution.py` lines `21` and `99–101`:
  - `AUDIT_LOG_PATH = REPO_ROOT / "results" / "audit" / "live_execution_attempts.jsonl"`
  - `_write_blocked_attempt()` appends directly to `AUDIT_LOG_PATH`.
- **Test Callers Missing Isolation**:
  - `tests/test_live_execution_authorization.py` already monkeypatched `AUDIT_LOG_PATH`.
  - Five other test files referencing live execution/providers did **not** patch `AUDIT_LOG_PATH`: `tests/test_governance_regression.py` (runs in both `--mode engineering` and `--mode governance`), `tests/test_providers.py`, `tests/test_dashboard.py`, `tests/test_non_destructive_framework.py`, and `tests/test_round_01_pipeline.py`.

## 4. Impact on Research Provenance & Retention
- **Research Provenance Impact**: **None.** Zero live provider calls succeeded, zero model outputs were produced, and `execution_authorized` remained `false` throughout.
- **Official History Recommendation**: Keep the existing `24` appended lines in place (append-only discipline — do not rewrite history), and prevent all future test runs from appending to the production log via `tests/conftest.py`.

## 5. Remediation Implemented
- Added an autouse pytest fixture in `tests/conftest.py` redirecting `experiments.live_execution.AUDIT_LOG_PATH` to a per-test `tmp_path` file (`isolated_live_execution_attempts.jsonl`).
- Added regression test `tests/test_audit_log_isolation.py` proving:
  1. `authorize_live_execution()` still fails closed (`LiveExecutionBlockedError` raised).
  2. Test-generated blocked attempts write to the isolated temporary file.
  3. Production `results/audit/live_execution_attempts.jsonl` SHA-256 and byte size remain **unchanged**.
- Production runtime logging behaviour in `experiments/live_execution.py` is **100% unchanged**.
