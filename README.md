# Break the Bias

Controlled evaluation of **decision integrity** in LLM-assisted hiring assessments.

## Setup

1. Use Python 3.11 or newer. In PowerShell, create and activate a virtual environment and install the project:
   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e ".[dev]"
   ```
2. Copy `.env.example` to `.env` and configure the provider variables only when a separately authorized live run requires them.
3. If credentials have been provisioned for a separately authorized run, verify provider configuration without printing secrets:
   ```powershell
   python scripts/check_provider_config.py
   ```
4. Live provider smoke tests are not part of offline verification. Do not run them unless Phase 7 explicitly authorizes live execution; the current project state is unauthorized and must remain fail-closed.
   ```powershell
   python scripts/smoke_test_providers.py --provider groq
   python scripts/smoke_test_providers.py --provider gemini
   python scripts/smoke_test_providers.py --provider both
   ```
5. Run the test suite:
   ```powershell
   python -m pytest -q
   ```
6. Launch the Round 1 research dashboard:
   ```powershell
   python dashboard/app.py --experiment-dir experiments/flash_lite_round_01 --port 8501
   ```

## Data Integrity

`data/candidates/master_profiles_v1.json` is immutable (SHA-256: `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`). Baseline LLM evaluation remains blocked until independent human evidence adjudication is explicitly approved.
