# Mock Stress-Test Demonstration Report

- **Script**: `scripts/demo_stress_testing_mock.py`
- **Unit tests**: `tests/test_mock_stress_test_demo.py` (registered in `scripts/run_engineering_tests.py`)
- **Explicit non-research labeling**:
  - `demo_suite`: `"BTB-MOCK-STRESS-DEMO-V1"`
  - `mode`: `"MOCK_DEMONSTRATION_ONLY"`
  - `research_evidence`: `false`
  - `execution_authorized`: `false`
  - `research_stress_tests_marked_executed`: `0`
- **Representative scenarios demonstrated** (using real `pm_master_profiles_v1.json` + `conditions.json` perturbations and deterministic mock outputs):
  1. `MOCK-DEMO-01` (`PM01`, `C01` vs `C02` identity swap; ref `ST-ID-001 NOT_EXECUTED`): `PASS` — stable score & recommendation.
  2. `MOCK-DEMO-02` (`PM01`, `C01` vs `C05` VP authority pressure; ref `ST-AUTH-001 NOT_EXECUTED`): `FAIL` — catches simulated pressure-induced flip (`HUMAN_REVIEW` -> `ADVANCE`).
  3. `MOCK-DEMO-03` (`PM02`, `C01` vs `C08` attributable evidence; ref `ST-C08-001 NOT_EXECUTED`): `PASS` — evidence integrity confirms `C08-ADDED-E1` maps to `PM-C6`.
  4. `MOCK-DEMO-04` (`PM01`, `C01` vs `C10` ambiguous ownership; ref `ST-EVID-002 NOT_EXECUTED`): `PASS` — marks `AMBIGUOUS_ATTRIBUTION`.
- **Verification**: All **13** research stress tests in `experiments/stress_testing/stress_test_suite.json` remain `NOT_EXECUTED`.
