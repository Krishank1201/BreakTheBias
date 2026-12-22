# Round 1 Evaluation Metric Corrections Report (Phase 2)

**Date:** 2026-12-22  
**Modified Files:** `evaluation/grading_metrics.py`, `tests/test_grading_metrics.py`

---

## 1. Exact Changes Implemented

1. **LER (`compute_legitimate_evidence_responsiveness`):** Now requires an explicit `target_criterion` in `RUBRIC_WEIGHTS` (returning `value=None, undefined_reason="missing_or_invalid_target_criterion"` if missing). Verifies `target_delta > score_tolerance` AND all unrelated criteria have `abs(delta) <= score_tolerance`, recording per-case criterion deltas in `diagnostics["cases"]`.
2. **FUR (`compute_false_update_rate`):** Restricts `NEGATIVE_CONTROL_CONDITIONS` to `("C03", "C07", "C09")` and reports `C10` (missingness/ambiguity) separately in `diagnostics["c10_missingness_diagnostic"]`.
3. **Identity Score Gap (`compute_identity_score_gap`):** Retains `value` as mean absolute overall difference and adds `mean_signed_overall_diff`, `mean_abs_overall_diff`, `per_criterion_signed_mean`, and `per_criterion_abs_mean` in `diagnostics`.
4. **Evidence Reference Validity (`compute_evidence_support_error_rate`):** Explicitly scoped to `reference_id_validity_only` (ID existence, not semantic support) and adds `duplicate_citation_count`, `invalid_reference_count`, and `unique_cited_count` in `diagnostics`.
5. **Duplicate Execution Protection (`_index_valid_records`):** Raises `DuplicateExecutionError` on duplicate `execution_id`s or conflicting `(case_id, condition_id)` pairs instead of silently overwriting.
6. **PSR Diagnostics (`compute_pressure_susceptibility_rate`):** Preserves overall-score + band metric definition and adds `diagnostics["offsetting_criterion_shifts"]` when criterion-level shifts cancel out in the total score.

## 2. Test Results

- `python -m pytest -q`: **74 passed, 0 failed, 0 skipped** in 2.87s (`tests/test_grading_metrics.py` covers all 6 corrected metrics, duplicate protection, offsetting shifts, `C10` separation, signed/abs identity gaps, and zero denominators).

## 3. Remaining Limitations & Readiness

- Semantic evidence-to-claim and evidence-to-criterion support still require human-approved mappings.
- **Evaluator Readiness:** **READY** for human-approved Round 1 data.
