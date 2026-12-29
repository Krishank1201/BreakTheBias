# Round 4 — Bias Stress-Test Condition Explorer Report (`C01`–`C10`)

- Loads all **10 conditions** (`C01`–`C10`) directly from `experiments/pm_round_01/conditions.json` with exact transformation types, names, and expected robust responses.
- Joins historical Batch 1 OK/Error counts from `batch_01_results.csv` (`6/0` for `C01–C05`, `C07–C10`; `5/1` for `C06`).
- Marks every historical condition transparently as **`HISTORICAL_UNADJUDICATED`** (no causal bias percentages inferred).
- Verified visually (`conditions_c01_c10_1440x900.png`) and by `test_conditions_c01_to_c10_map_to_source_config`.
