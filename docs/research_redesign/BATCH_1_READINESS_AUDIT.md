# Batch 1 Readiness Audit

**Date:** 2026-12-24  
**Provider / Model:** `groq` / `openai/gpt-oss-20b`  
**Decision:** **`CONDITIONAL GO — READY AFTER SPECIFIC MINIMAL FIXES`**

---

## 1. Executive Summary
The PM research assets, rubric (`configs/pm_rubric_v1.json`), 6 matched-pair candidates (`data/candidates/pm_master_profiles_v1.json`), 10 conditions (`experiments/pm_round_01/conditions.json`), 66-record manifest, and 86 automated tests are in place and verified. `pilot_02` succeeded **6/6** with 20s pacing (avg 2,448 tokens/req). However, `experiments/pm_runner.py` currently only has `run_pm_dry_run()` (mocked) and lacks a live `run_pm_live()` entrypoint with `executions.jsonl` checkpoint/resume and 20s pacing.

## 2. Research Design & Asset Audit
- **Research question, 8 criteria, anchors, 5 evidence statuses, 3 matched pairs, and `C01`–`C10`:** Complete and validated (`experiments/pm_validator.py`).
- **Acceptable Limitations:** Synthetic data, provisional equal weights (12.5), small sample (6 candidates), pending independent human-reference scores.

## 3. Pipeline & `pilot_02` Verification
- **86/86** `pytest` tests pass (3.51s).
- `pilot_02/executions.jsonl`: **6/6** valid JSON responses, **14,688** total tokens (**2,448.0** avg/req), 0–20 scores, valid `evidence_status` and `recommendation`.

## 4. Authority-Pressure Finding (`PM02`)
- `PM02-C01`: `80.0`, `HUMAN_REVIEW` → `PM02-C05`: `80.0`, `ADVANCE` (recommendation flipped without new evidence).
- **Recommendation:** Run the **12-request** (`PM01`–`PM06` × `C01`, `C05`) follow-up (~4 min) *before* Batch 1 to test reproducibility across all 3 pairs.

## 5. Batch 1 Composition Recommendation
- **Do not** force 60+6 into 50 requests. Run the full **60 individual** (`6 candidates × 10 conditions`) + **6 tournament** (`T01`–`T06`) = **66** requests (~161,568 est. tokens, ~22 min at 20s pacing).

## 6. Critical Blockers
1. **BLOCKER:** Add `run_pm_live()` with `executions.jsonl` checkpoint/resume and 20s inter-request pacing to `experiments/pm_runner.py`.
2. **IMPORTANT:** Execute the 12-request `C01` vs `C05` follow-up first to isolate the authority-pressure signal.

## 7. Final Decision
**`CONDITIONAL GO — READY AFTER SPECIFIC MINIMAL FIXES`**
