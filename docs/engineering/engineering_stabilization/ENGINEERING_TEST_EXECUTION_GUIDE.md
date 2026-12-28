# Engineering Test Execution Guide

## PowerShell Commands (from repository root `BreakTheBias`)

1. **Run Engineering + Governance Regression (excludes `HISTORICAL_PROVENANCE` explicitly)**:
   ```powershell
   & "C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe" scripts/run_engineering_tests.py --mode engineering
   ```
   - Runs all 20 `ENGINEERING_REGRESSION` + 3 `GOVERNANCE_AUTHORIZATION` modules.
   - Prints all selected and excluded modules with their exact classification.
   - Verifies `ProtectedArtifactGuard` before and after execution.
   - Does **not** label the complete repository suite as passing while `HISTORICAL_PROVENANCE` tests remain blocked.

2. **Run Governance Authorization Only**:
   ```powershell
   & "C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe" scripts/run_engineering_tests.py --mode governance
   ```

3. **Run Historical Provenance Diagnostics (read-only)**:
   ```powershell
   & "C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe" scripts/diagnose_historical_provenance.py
   ```

4. **Run Historical Provenance Tests (read-only; expects 7 `BLOCKED_BY_HISTORICAL_PROVENANCE` failures until custodian adjudication)**:
   ```powershell
   & "C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228\Scripts\python.exe" scripts/run_engineering_tests.py --mode historical
   ```
