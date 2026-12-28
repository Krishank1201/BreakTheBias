# Clean Environment Reproduction Instructions

These commands use Python 3.13 because it is the supported interpreter available on the verified Windows host. Python 3.11 is not installed there. The project requires Python `>=3.11`.

## Create and activate an isolated environment

From the repository root in PowerShell:

```powershell
$cleanEnv = Join-Path $env:TEMP "BreakTheBias-clean313"
py -3.13 -m venv $cleanEnv
& "$cleanEnv\Scripts\Activate.ps1"
```

If that exact environment path already exists, inspect it and choose a new unique name; do not overwrite it. The verified run used `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228`.

## Install and verify

```powershell
python -m pip install -e ".[dev]"
python -m pip check
python -m compileall -q dashboard experiments providers tests
python -m pytest -q tests/test_reproducibility.py tests/test_live_execution_authorization.py tests/test_dashboard.py tests/test_pm_assets.py tests/test_pm_pipeline.py tests/test_round_01_pipeline.py tests/test_providers.py tests/test_stress_testing.py tests/test_cross_model.py tests/test_orchestration.py
python -m pytest -q
```

The install is editable and needs the source repository to remain available. Dependencies are declared with lower bounds and no lockfile exists, so future installs may resolve different compatible versions. Record `python -m pip list --format=json` with each new environment rather than treating an editable `pip freeze` line as a lock.

Verify isolation before testing:

```powershell
python -c "import sys,site; print(sys.executable); print(sys.prefix); print(sys.base_prefix); print(site.ENABLE_USER_SITE)"
python -m pip --version
```

Expected: executable and `sys.prefix` under the new environment, `sys.prefix != sys.base_prefix`, user site disabled, and pip located under the venv. Do not install into global Python.

## Run and stop the dashboard

```powershell
python dashboard/app.py --mode research --repo-root . --port 8501
```

Open `http://127.0.0.1:8501/`. Stop with `Ctrl+C`; confirm the listener is closed before ending the session. If the port is occupied, choose a different loopback port and update the browser URL.

No `.env` or provider credentials are needed for the dashboard. Do not run provider smoke tests or live runner commands. The gate must remain false:

```text
execution_authorized=false
```

## TLS troubleshooting

The verified install used default certificate verification and succeeded. The observed pip config was empty, with no proxy or custom CA environment variables set. If TLS fails in another environment, use the organization's approved CA/proxy configuration and retry with normal verification. Do not use trusted-host flags, disable TLS, replace the package source with an unapproved mirror, or omit declared providers.
