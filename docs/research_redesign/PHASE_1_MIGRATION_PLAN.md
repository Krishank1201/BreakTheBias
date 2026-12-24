# Phase 1: Migration Plan (Phases 2–4, Updated)

Configuration-driven, versioned role/rubric support; historical Python artefacts remain intact.

| File / Path | Responsibility | Required Change (Phase 2+) | Risk | Tests Required |
|---|---|---|---|---|
| `configs/pm_rubric_v1.json` (new) | 8-criterion PM rubric (12.5 each) | Define criteria, anchors, abstention rules | Medium | Weight-sum=100 & schema test |
| `data/candidates/pm_master_profiles_v1.json` (new) | 6 candidates (3 matched pairs) | Author boundary PM profiles + counterfactuals | High | Schema, pair-balance, SHA-256 |
| `experiments/human_reference_gate.py` | Rubric & approval gate | Support nullable scores, `INSUFFICIENT_EVIDENCE`, config-driven weights | Medium | Nullable-score & abstention tests |
| `experiments/baseline_runner.py` | Prompt builder & orchestrator | Config-driven role/rubric/conditions | Medium | Prompt isolation & schema tests |
| `evaluation/grading_metrics.py` | Deterministic metrics | Parameterize rubric + abstention/order metrics | Medium | Unit tests for all metrics |
| `experiments/pm_round_01/` (new) | PM Round 1 artefacts | Separate manifest, conditions, metadata, tournament manifest | Low | Manifest & permutation validation |
