# Environment Verification Report

## Declared Requirements (`pyproject.toml` & `README.md`)

- **Python**: `>=3.11`
- **Core dependencies**: `groq>=0.37.1`, `google-genai>=1.0.0`, `python-dotenv>=1.0.0`, `PyYAML>=6.0`, `pydantic>=2.0.0`
- **Dev optional dependencies**: `pytest>=8.0.0`
- **Package discovery**: explicit `dashboard*`, `evaluation*`, `experiments*`, `providers*`

## Isolated Clean Environment Verification

- **Environment**: `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228` (outside repository working tree)
- **Python version**: `3.13.2` (satisfies `>=3.11`)
- **Editable install**: `break-the-bias 0.1.0` -> `C:\Users\HPCS\Desktop\BreakTheBias\BreakTheBias`
- **Resolved key packages**: `groq 1.7.0`, `google-genai 3.12.0`, `python-dotenv 1.2.5`, `PyYAML 6.0.5`, `pydantic 2.14.4`, `pytest 9.2.0`
- **`pip check`**: `No broken requirements found.` (exit code `0`)
- **Offline imports**: `dashboard.app`, `providers.groq_client`, `providers.gemini_client`, `experiments.pm_runner`, `evaluation` all import cleanly without constructing live clients or making network calls.
- **Credentials / `.env`**: No `.env` file configured; `.env.example` remains template-only with blank keys; `execution_authorized=false`.

## Note on Offline Sandbox PyPI Access

Creating a brand-new venv inside the restricted sandbox without network access failed during `pip install` (`No matching distribution found for setuptools>=68.0`) because PyPI is unreachable inside the sandbox; the pre-built isolated Python 3.13 environment in `%TEMP%` was verified directly with `pip check`, `compileall`, and `pytest`.
