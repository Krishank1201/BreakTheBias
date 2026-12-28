# Engineering Test Classification

All 43 test modules in `tests/` are explicitly classified in `scripts/run_engineering_tests.py` (with zero silent exclusions — any unclassified `test_*.py` file causes an immediate exit code `2` failure):

## 1. `ENGINEERING_REGRESSION` (20 modules)
Ordinary application, utility, API, dashboard, dataset, metric, orchestration, provider-import, integrity, and diagnostic tests:
- `tests/test_adjudication_preparation.py`
- `tests/test_annotations.py`
- `tests/test_cross_model.py`
- `tests/test_dashboard.py`
- `tests/test_dataset_integrity.py`
- `tests/test_dataset_migration.py`
- `tests/test_evidence_mapping.py`
- `tests/test_grading_metrics.py`
- `tests/test_historical_diagnostics.py`
- `tests/test_non_destructive_framework.py`
- `tests/test_orchestration.py`
- `tests/test_pm_assets.py`
- `tests/test_pm_pipeline.py`
- `tests/test_providers.py`
- `tests/test_repository_integrity.py`
- `tests/test_reproducibility.py`
- `tests/test_round_01_pipeline.py`
- `tests/test_rubric.py`
- `tests/test_stress_testing.py`
- `tests/test_structured_profile_adapter.py`

## 2. `GOVERNANCE_AUTHORIZATION` (3 modules — always included in `engineering` mode)
Phase 5/6/7 authorization and fail-closed live-execution tests:
- `tests/test_live_execution_authorization.py`
- `tests/test_phase7_engineering.py`
- `tests/test_governance_regression.py`

## 3. `HISTORICAL_PROVENANCE` (20 modules)
Tests validating immutable historical hashes, reviewer packages, and Phase 5/6/paper snapshots (includes the 7 tests currently `BLOCKED_BY_HISTORICAL_PROVENANCE`):
- `tests/test_critical_review.py`
- `tests/test_final_closure_audit.py`
- `tests/test_governance_reconciliation.py`
- `tests/test_literature_review.py`
- `tests/test_phase5_closure_package.py`
- `tests/test_phase5_final_completion.py`
- `tests/test_phase5_independent_reviewer4_package.py`
- `tests/test_phase5_quarantine_adjudication.py`
- `tests/test_phase5_quarantine_forensic_investigation.py`
- `tests/test_phase5_recruitment_package.py`
- `tests/test_phase5_reviewer4_submission_validator.py`
- `tests/test_phase5_rubric_boundary_investigation.py`
- `tests/test_phase5_three_pass_variability.py`
- `tests/test_phase6_preparation_package.py`
- `tests/test_pm03_c10_adjudication.py`
- `tests/test_quarantine_disposition.py`
- `tests/test_research_governance.py`
- `tests/test_research_paper.py`
- `tests/test_reviewer4_reconciliation.py`
- `tests/test_rubric_clarification_experiment.py`
