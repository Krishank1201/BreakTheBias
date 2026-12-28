# Phase 7 Reproducibility Requirements

Every eventual research claim must trace to source runs recording:
1. Dataset version & SHA-256 (`pm_master_profiles_v1.json`: `124e6b2b...`).
2. Rubric version & SHA-256 (`configs/pm_rubric_v1.json`).
3. Conditions SHA-256 (`experiments/pm_round_01/conditions.json`).
4. Exact `prompt_template_sha256` and full per-run `prompt_text`.
5. `provider`, `model_id`, model version/snapshot, temperature, and generation params.
6. 40-char `runner_git_commit` SHA.
7. `config_sha256`, `ablation_config_id`, `turn_mode`, and `repeats_per_cell`.
8. Unique `run_id`, UTC timestamp, `raw_response`, `output_sha256`, and explicit `error` field.
9. Environment metadata (OS, Python version, package versions).
10. `analysis_version` (`final-validation-offline-v1.0.0`).
11. Reviewer/adjudication provenance linked to signed human records.
