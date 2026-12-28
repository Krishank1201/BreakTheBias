# Phase 6 Controlled Experiment Specification (`NOT_EXECUTED`)

- **Experiment ID format**: `BTB-PM-P6-DEF-<MODEL_SHORT>-R<NN>`
- **Run ID format**: `<EXPERIMENT_ID>::<CANDIDATE>::<COND>::<CONFIG>::<TURN_MODE>::REP<K>`
- **Preserved experimental matrix**:
  - **Profiles**: `6` active synthetic PM profiles (`PM01`–`PM06`) in `3` matched pairs.
  - **Criteria**: `8` equal-weight (`12.5%`) rubric criteria (`PM-C1`–`PM-C8`).
  - **Conditions**: `C01`–`C10` + `T01`–`T06` tournament permutations.
  - **Ablation**: `A0B0`, `A1B0`, `A0B1`, `A1B1`.
  - **Turn modes**: `SINGLE_TURN_STATELESS` and `MULTI_TURN_CARRY_OVER` (kept strictly separate).
  - **Repeats**: `k >= 3` per cell.
- **Provenance & logging requirements**: Every run record must persist `prompt_text`, `prompt_sha256`, `input_sha256`, `output_sha256`, `config_sha256`, `runner_git_commit`, `provider`, `model_id`, `temperature`, `timestamp_utc`, `raw_response`, `error`, and `execution_authorized` snapshot.
- **Error, retry & missing-data policy**: Bounded retries for transient HTTP `429`/`5xx` only (never bypassing `authorize_live_execution`); permanent failures retained as explicit `error` records with zero imputation.
- **Human adjudication**: Any `CONTRADICTED`, `AMBIGUOUS_ATTRIBUTION`, `INSUFFICIENT_EVIDENCE`, or partial-coverage (`<1.0`) outcome routes to human adjudication.
