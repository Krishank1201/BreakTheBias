# Break the Bias

Controlled evaluation of **decision integrity** in LLM-assisted hiring assessments.

## Setup

1. Copy `.env.example` to `.env` and configure `GROQ_API_KEY`, `GROQ_MODEL`, `GEMINI_API_KEY`, and `GEMINI_MODEL`.
2. Verify provider configuration (without printing secrets):
   ```powershell
   python scripts/check_provider_config.py
   ```
3. Run live provider smoke tests:
   ```powershell
   python scripts/smoke_test_providers.py --provider groq
   python scripts/smoke_test_providers.py --provider gemini
   python scripts/smoke_test_providers.py --provider both
   ```
4. Run the test suite:
   ```powershell
   python -m pytest -q
   ```
5. Launch the Round 1 research dashboard:
   ```powershell
   python dashboard/app.py --experiment-dir experiments/flash_lite_round_01 --port 8501
   ```

## Data Integrity

`data/candidates/master_profiles_v1.json` is immutable (SHA-256: `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`). Baseline LLM evaluation remains blocked until independent human evidence adjudication is explicitly approved.
