# Batch 1 Reproducibility Audit

## Verified Execution Record Counts (`experiments/pm_round_01/batch_01/executions.jsonl`)

Verified by read-only Python inspection (`inspect_readiness.py`):
- **Total records**: **66** planned / **66** parsed (`60` individual, `6` tournament).
- **Status breakdown**: **64** `success`, **2** `error` (`BTB-PM-R01-PM01-C06`, `BTB-PM-R01-T05`).
- **Disposition status**: **25** individual `READY_WITH_LIMITATIONS` (`200` criterion rows), **34** individual `QUARANTINED` (`101` issues), **5** tournament rankings `READY_WITH_LIMITATIONS`.

## Reproducibility Assessment

- **Offline post-processing & validation**: Reproducible without live provider calls (`tests/test_reproducibility.py`, `tests/test_pm_pipeline.py` pass).
- **Exact execution-time reproduction**: **NOT fully reproducible (`Blocked / Partial`)**:
  - `has_prompt_sha=66` (all 66 records record `prompt_sha256`, `provider`, `model_id`, `timestamp`, `latency_seconds`, `usage`, `raw_response`).
  - `has_prompt_text=0` (exact historical prompt text is **missing** from `executions.jsonl`).
  - `has_runner_rev=0` (exact execution-time Git commit / runner hash is **missing** from per-execution records; only commit-associated via `a2b6e687`).
  - Full configuration snapshots are not embedded per execution.
