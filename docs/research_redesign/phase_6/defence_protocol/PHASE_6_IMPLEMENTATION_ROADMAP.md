# Phase 6 Implementation Roadmap (Deferred Until Authorization)

*No production execution path was modified during this preparation task.*

| Order | File Path (Existing / New) | Current Responsibility | Proposed Change | Key Tests | Risk |
|---|---|---|---|---|---|
| 1 | `experiments/defence/normalization.py` (new) | None | Layer 1 canonical JSON serializer & Layer 2 allowlist signal isolator | Unit tests on `C02`–`C06` stripping & leakage | Low |
| 2 | `experiments/defence/validators.py` (new) | Logic split across `stress_testing/assertions.py` | Layers 4–8 deterministic attribution, eligibility, contradiction, and coverage checks | Reuse Batch 1 quarantine fixtures (`QI-001`..`101`) | Low |
| 3 | `experiments/pm_runner.py` (existing) | Combined prompt execution | Add optional `defence_config` flag (`A0B0`/`A1B0`/`A0B1`/`A1B1`) + embed `prompt_text` & `runner_git_commit` | Mocked offline runner tests; keep fail-closed gate | Medium |
| 4 | `evaluation/grading_metrics.py` (existing) | Core metrics | Add helper wrappers for abstention correctness & ownership accuracy | Exact-arithmetic fixture tests | Low |
| 5 | `experiments/orchestration/workflow_registry.json` (existing) | `OFFLINE_ONLY` registry | Register `PHASE6_ABLATION` workflow (keep `BLOCKED` until Phase 7 auth) | `test_orchestration.py` & `test_governance_regression.py` | Low |
