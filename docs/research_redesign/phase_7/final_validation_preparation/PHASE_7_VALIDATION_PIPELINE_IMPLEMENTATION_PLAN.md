# Phase 7 Validation Pipeline Implementation Status

- **Implemented offline (`experiments/final_validation/`)**:
  - `manifest.py`: Run manifest validation + exact `(candidate_id, condition_id, repeat_index)` pairing.
  - `metrics.py`: All `10` Phase 6 metrics with explicit `INSUFFICIENT_DATA` zero-denominator guards.
  - `stats.py`: `wilcoxon_signed_rank`, `mcnemar_exact`, `clustered_bootstrap_ci`, `holm_bonferroni`.
  - `pipeline.py`: End-to-end offline analysis report generator (`synthetic_test_only=True` by default).
- **Planned (only after Phase 7 authorization)**:
  - Wire authorized JSONL reader CLI and immutable output-artifact writer (never connected to live provider calls).
