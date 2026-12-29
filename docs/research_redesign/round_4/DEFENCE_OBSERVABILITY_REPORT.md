# Round 4 — Defence Layer Observability Report

- Documents all **11 layers** of the offline defence architecture mapped directly to `experiments/defence/{normalization,schemas,validators,scoring,ablation}.py`.
- Displays four separate status columns for every layer:
  - **Implemented**: **`YES`** (`11/11`)
  - **Unit Tested**: **`YES`** (`11/11`)
  - **Observed in Historical Batch 1**: **`NO`** (`0/11` — defence did not exist during Batch 1)
  - **Empirically Validated**: **`NO`** (`0/11` — pending authorized Phase 6 runs)
- Verified visually (`defence_layers_1440x900.png`) and by `test_defence_layers_distinguish_implementation_from_execution`.
