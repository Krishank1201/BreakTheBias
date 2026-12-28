# Clean-Environment Offline Demo Guide

## Reproducible PowerShell Setup & Launch (from repository root `BreakTheBias`)

```powershell
# 1. Create and activate an isolated Python 3.11+ virtual environment (outside repo recommended)
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"

# 2. Verify dependency consistency (no .env or live API keys needed)
python -m pip check

# 3. Verify governance fail-closed state (32 tests)
python scripts/run_engineering_tests.py --mode governance

# 4. Run engineering + governance regression suite
python scripts/run_engineering_tests.py --mode engineering

# 5. Run the deterministic MOCK stress-test pipeline demonstration
python scripts/demo_stress_testing_mock.py

# 6. Check read-only historical provenance diagnostics
python scripts/diagnose_historical_provenance.py

# 7. Launch the read-only research dashboard (Ctrl+C to stop)
python dashboard/app.py --mode research --port 8501
```

## Notes
- Verified offline in Python `3.13.2` (`C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228`).
- No `.env` file, API key, or live provider call is required for any step above.
- Phase 5 remains `OPEN`, Phase 6 `PREPARATION_ONLY`, Phase 7 `UNAUTHORIZED`, `execution_authorized=false`.
