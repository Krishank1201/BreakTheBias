# Scoring and Evidence Validation Audit

## Rubric & Scoring Mechanics (`configs/pm_rubric_v1.json`, `evaluation/grading_metrics.py`)

- **Criteria**: **8** (`PM-C1` through `PM-C8`), equal weight (`12.5` each, summing to `100.0`).
- **Raw score scale**: `0`–`20` per criterion; final score normalized `/100`.
- **Evidence statuses**: `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`.
- **Coverage policy**: `min_evidence_coverage: 0.5`; below threshold recommends `INSUFFICIENT_EVIDENCE`.
- **Verification**: `Verified by automated test` (`tests/test_grading_metrics.py`, `tests/test_pm_pipeline.py`, `tests/test_rubric.py`).
- **Placeholder modules (`Not Implemented`)**: `evaluation/criterion_metrics.py`, `evaluation/parsing_metrics.py`, `evaluation/recommendation_metrics.py`, `evaluation/statistical_analysis.py` are **0 bytes**.

## Quarantine & Evidence-Reference Findings (Batch 1)

- **Eligible**: **25** individual executions (`200` criterion-level rows).
- **Quarantined**: **34** successful individual executions with **101** evidence-reference issues (`0` overlap with eligible 200).
- **C08 Mapping Discrepancy**: `C08-ADDED-E1` targets `PM-C6`, and forensic investigation confirmed two actual C08-added mismatches (`PM02-C08/PM-C5` and `PM04-C08/PM-C4`).
- **Human Review Boundaries**: `H1` and `H2` were completed by the same individual (`99.5%` within-person consistency, not independent reliability). `PM03-C10::PM-C6` and all 101 quarantine dispositions remain pending.
