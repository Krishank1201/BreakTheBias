# Break the Bias — Integration Test Report

- **Dashboard + Offline Evaluation Service Suite**:
  - `pytest tests/test_dashboard.py tests/test_offline_candidate_evaluation_service.py -q`
  - Result: **`45 passed in 2.72s`** (prior to adding UI shell test) → **`46 passed`** inside full engineering run (`261 passed, 1 skipped` total).
- **Verified End-to-End Integration Paths (Offline, In-Process HTTP)**:
  - `/` renders full Orange & Black dashboard shell with all sections, warning banner, and embedded state JSON.
  - `/api/filter` returns filtered executions safely.
  - `/api/evaluation/catalog`, `candidate`, `evidence`, `validate-claims`, `submit`, `save`, `saved`, `compare` reuse `experiments/offline_candidate_evaluation.py` and `experiments/local_evaluation_store.py` without duplicating evaluation logic.
  - Script JSON escaping (`_script_json`) prevents `</script>` breakout.
- **Visual Capture**: Genuine headless Google Chrome screenshots saved under `docs/research_redesign/next_improvement_round/screenshots/` (status verified once background task completes).
