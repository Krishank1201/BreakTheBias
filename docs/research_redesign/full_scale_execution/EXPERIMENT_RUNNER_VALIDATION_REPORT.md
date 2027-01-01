# Experiment Runner Validation Report
- **Command:** `pytest tests/test_defence_*.py tests/test_pm_pipeline.py tests/test_final_validation_pipeline.py -q`
- **Result:** **54 passed in 0.92s** (exit code `0`).
- **Governance Suite:** `scripts/run_engineering_tests.py --mode governance` -> **33 passed, 1 failed** (`GeminiProvider` mock target fails while `google-genai` is absent from `.venv`).
