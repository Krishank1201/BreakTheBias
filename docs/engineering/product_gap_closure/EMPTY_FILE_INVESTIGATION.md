# Empty File Investigation

All **13** zero-byte files in the `BreakTheBias` repository were inventoried and checked for active imports and references:

## Protected / Research-Data Placeholders (MUST Remain Empty — Do Not Fabricate)
1. `data/candidates/master_profiles_v2.json` (`0` bytes): Reserved for human-approved v2 promotion. `master_profiles_v2.proposed.json` (32 profiles) must NOT be promoted automatically.
2. `data/annotations/reviewer_02.json` (`0` bytes): Reserved for real human Reviewer 2 scores. Must NOT be populated with fabricated data.
3. `data/annotations/adjusted_reference_scores.json` (`0` bytes): Reserved for adjudicated human reference scores. Must NOT be populated with fabricated data.
4. `configs/baseline_prompt.txt` (`0` bytes): Legacy Phase 1 prompt template; `experiments/baseline_runner.py` already provides a safe fallback when empty. Left untouched.

## Legacy Zero-Byte Python & Config Placeholders (No Active Imports — Keep as Reserved/Deprecated)
5. `evaluation/criterion_metrics.py` (`0` bytes): Zero imports. Active scoring/metric logic lives in `evaluation/grading_metrics.py`.
6. `evaluation/parsing_metrics.py` (`0` bytes): Zero imports.
7. `evaluation/recommendation_metrics.py` (`0` bytes): Zero imports. Recommendation flip rate lives in `evaluation/grading_metrics.py`.
8. `evaluation/statistical_analysis.py` (`0` bytes): Zero imports. Active Batch 1 analysis lives in `scripts/`.
9. `experiments/counterfactual_runner.py` (`0` bytes): Zero imports. Superseded by `experiments/pm_runner.py` and `experiments/stress_testing/`.
10. `experiments/qualification_sensitivity.py` (`0` bytes): Zero imports.
11. `experiments/rubric_v1.json` (`0` bytes): Duplicate placeholder; active rubric is `configs/rubric_v1.json` (and PM rubric is `configs/pm_rubric_v1.json`).

## Empty Legacy Test Files
12. `tests/test_annotations.py` (`0` bytes): Reserved pending real Phase 1 annotations.
13. `tests/test_evidence_mapping.py` (`0` bytes): Reserved pending real Phase 1 evidence-mapping fixtures.
