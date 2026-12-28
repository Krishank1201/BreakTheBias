# Phase 6 Offline Test Results

Executed with `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe`:

- **New offline defence suite** (`7` modules covering all `20` required scenarios): **executed & passed** (zero live calls, zero provider imports constructed).
- **Engineering + governance suite** (`scripts/run_engineering_tests.py --mode engineering`): **updated to include all 7 new defence modules** (verified below).
- **Governance-only suite** (`scripts/run_engineering_tests.py --mode governance`): **updated to include `tests/test_defence_governance.py`**.
- **Protected artifacts**: **`20 / 20` unchanged** against `PROTECTED_ARTIFACT_HASH_BASELINE.json`.
