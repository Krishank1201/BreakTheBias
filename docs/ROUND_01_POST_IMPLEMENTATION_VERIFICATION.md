# Round 1 Post-Implementation Verification

**Date:** 2026-12-22  
**Repository:** `d:\Krish\GHCI\BreakTheBias`  
**Scope:** Read-only verification of Round 1 infrastructure (no existing files modified, no live API calls).

---

## 1. Ten Execution Statuses

- **Defined:** `EXECUTION_STATUSES` in `experiments/baseline_runner.py` lists all 10 statuses (`pending`, `validating`, `running`, `api_error`, `retry_pending`, `failed`, `invalid_output`, `behavioural_pass`, `behavioural_failure`, `inconclusive`).
- **Implemented & handled in `run_round_01()`:**
  - `pending` (initial manifest status)
  - `retry_pending` (logged before retry on retryable `ProviderError`)
  - `api_error` (logged when `ProviderError` exhausts retries or is non-retryable)
  - `invalid_output` (logged on `json.JSONDecodeError`)
  - `behavioural_pass` (logged on valid JSON response)
- **Partially implemented (defined in `EXECUTION_STATUSES`, not yet emitted by `run_round_01()`):**
  - `validating`, `running`, `failed`, `behavioural_failure` (requires deterministic evaluator), `inconclusive` (requires uncertain-timeout handling).

---

## 2. Six Primary Research Metrics

- **Status:** **NOT IMPLEMENTED** in code.
- **Evidence:** `configs/metrics_v1.json` documents the 6 headline metrics, but all 5 files in `evaluation/` (`criterion_metrics.py`, `grading_metrics.py`, `parsing_metrics.py`, `recommendation_metrics.py`, `statistical_analysis.py`) remain **0 bytes**.

---

## 3. Checkpoint / Resume Behaviour

- **Implemented:** `load_completed_execution_ids()` and `run_round_01()` in `experiments/baseline_runner.py` append each attempt to `executions.jsonl`, skip `TERMINAL_SUCCESS_STATUSES`, and preserve earlier `retry_pending` attempts.
- **Tested:** `test_mocked_interruption_after_23_and_resume` and `test_mocked_retry_and_invalid_output_classification` in `tests/test_round_01_pipeline.py` (both PASS).
- **Gap:** Uncertain post-submission timeouts are not yet separately classified as `inconclusive`.

---

## 4. Raw Response & Request Payload Preservation

- **Implemented:** `_append_record()` in `experiments/baseline_runner.py` writes `prompt`, `request_payload`, `prompt_sha256`, `payload_sha256`, `raw_response`, `parsed_output`, `usage`, `request_id`, `latency_seconds`, `error`, `sdk_version`, and `model_id` for every attempt.
- **Tested:** Verified in `test_mocked_50_record_dry_run` and `test_mocked_retry_and_invalid_output_classification`.

---

## 5. Human-Reference Approval Gate

- **Implemented:** `run_round_01()` defaults to `require_human_approval=True`, calling `validate_manifest(..., require_human_approval=True)` and `validate_human_reference_approval()` in `experiments/human_reference_gate.py`.
- **Tested:** `test_human_approval_gate_blocks_pending` and `test_manifest_semantic_validation` confirm execution is blocked while `pending_adjudication`.

---

## 6. Model Pinning (`gemini-3.5-flash-lite`)

- **Implemented:** `enforce_round_01_model_pin()` in `experiments/round_01_pinning.py` rejects any provider != `"gemini"`, any model != `"gemini-3.5-flash-lite"`, and any conflicting `GEMINI_MODEL` env var.
- **Tested:** `test_pinning_accepts_exact_model`, `test_pinning_rejects_other_or_missing_models`, `test_pinning_rejects_other_providers`, `test_pinning_rejects_env_var_override` (all PASS).

---

## 7. Mocked Test Coverage Summary

- **Covered & Passing (66/66 in `python -m pytest -q`):** Model pinning, approval gate, manifest validation, 50-record mocked dry run, 23-record interruption + resume, `retry_pending`/`api_error`/`invalid_output` classification.
- **Not Covered (Unimplemented):** Deterministic evaluator (`behavioural_failure`), 6 primary metrics (`evaluation/*.py`), `inconclusive` timeout state, and live `gemini-3.5-flash-lite` API connectivity.
