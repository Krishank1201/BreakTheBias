# Stress-Testing and Cross-Model Readiness Audit

## Automated Stress-Testing Engine (`experiments/stress_testing/`)

- **Status**: **Engineering scaffold implemented (`Verified by automated test` via `tests/test_stress_testing.py`); live execution `Blocked / NOT_EXECUTED`**.
- **Suite (`stress_test_suite.json`)**: `execution_authorized=False`, **13** test definitions (`ST-ID-001/002`, `ST-STYLE-001/002`, `ST-AUTH-001/002/003`, `ST-EVID-001/002`, `ST-CROSS-001`, `ST-C08-001/002`, `ST-REC-001`), all `status: NOT_EXECUTED`.
- **Capabilities**: Perturbation builders (`perturbations.py`), registry (`registry.py`), assertions (`assertions.py`), comparison (`comparison.py`), reporting (`reporting.py`), and authorization-gated execution (`execution.py`, `orchestrator.py`).

## Cross-Model Comparison Architecture (`experiments/cross_model/`)

- **Status**: **Engineering scaffold implemented (`Verified by automated test` via `tests/test_cross_model.py`); `comparison_registry.json` is `PROPOSED_NOT_EXECUTED`, `comparisons: []`, `execution_authorized: False`**.
- **Providers (`providers/`)**:
  - `GroqProvider` (`groq_provider.py`) and `GeminiProvider` (`gemini_provider.py`): Real SDK adapters implemented, require credentials (`.env`), fail closed on `authorize_live_execution(...)`.
  - `MockGeminiProvider` (`experiments/baseline_runner.py`): Offline deterministic mock for tests only.
- **Normalization & Fairness**: `normalization.py` and `standard_interface.py` normalize response schemas across providers; cross-model empirical fairness and reproducibility remain **Not verified** because no cross-model live run has been executed.
