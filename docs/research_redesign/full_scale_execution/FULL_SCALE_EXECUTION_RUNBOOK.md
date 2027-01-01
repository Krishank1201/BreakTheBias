# Full-Scale Execution Runbook
1. Resolve `google-genai>=1.0.0` in `.venv` (`pip install google-genai`).
2. Complete remaining Phase 5/6 human gates and set `execution_authorized: true` in `EXPERIMENT_EXECUTION_GATE.json`.
3. Launch controlled execution (example command once authorized):
   `python -m experiments.pm_runner --matrix docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv --output-dir results/full_scale_run_01`
4. Run post-execution analysis via `experiments/final_validation/pipeline.py`.
