# Implementation Decisions

## Prioritization Criteria
1. User-facing impact for offline demonstration.
2. Alignment with core Break the Bias workflow (`build_perturbed_pair` -> evaluate -> compare -> assert).
3. Zero risk to protected historical artifacts and governance gates.
4. Zero unnecessary churn to functioning subsystems.

## Decisions Made

- **Implemented (`GAP-01`)**: Created `scripts/demo_stress_testing_mock.py` and `tests/test_mock_stress_test_demo.py`, registered in `scripts/run_engineering_tests.py`. Reuses the existing `experiments/stress_testing` modules (`build_perturbed_pair`, `compare_baseline_perturbed`, `evaluate_evidence_integrity`, `evaluate_recommendation_stability`, `classify_stress_result`) with clearly labelled deterministic mock outputs across `C02`, `C05`, `C08`, and `C10`.
- **Preserved Empty (`GAP-02`–`GAP-05`, `GAP-12`–`GAP-13`)**: Did NOT fabricate reviewer annotations, adjusted reference scores, approved v2 datasets, or legacy Phase 1 prompts.
- **Deferred / Deprecated (`GAP-06`–`GAP-11`)**: Did NOT write speculative code into unimported legacy 0-byte stubs merely to inflate completion percentage.
- **Preserved Dashboard/API Contract**: `dashboard/app.py` already exposes all 8 research sections, strict query validation, structured error responses, and fail-closed `/api/execute` behavior; no risky rewrites were introduced.
