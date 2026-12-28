# Dependency and Deployment Readiness

## Python and dependencies

- `pyproject.toml` declares Python `>=3.11`; the full and focused pytest runs used Python 3.10.11, so they do not certify the supported minimum.
- Python 3.13.2 is available and `py -3.13 -m compileall -q dashboard experiments providers tests` passed after the final code changes.
- Installing project dependencies in an isolated Python 3.13 environment failed due a PyPI TLS `DECRYPTION_FAILED_OR_BAD_RECORD_MAC` error. No dependencies were installed into the normal environment and pytest was not run on 3.13.
- Provider and utility dependencies are specified with lower bounds (`groq`, `google-genai`, `python-dotenv`, `PyYAML`, `pydantic`, and pytest); no dependency lockfile was found. This leaves dependency resolution/version drift as a reproducibility risk.

## Configuration and Windows setup

- `.env.example` contains blank Groq/Gemini credential placeholders and model defaults; no credential value is committed there.
- `.gitignore` ignores `.venv/`; the bounded scan found no `.env` file tracked in Git.
- README documents a PowerShell setup using Python 3.11+, `py -3.11 -m venv .venv`, activation, and editable install.
- The current environment is Windows. Python 3.13 compilation passed, but Python 3.13 dependency installation and pytest remain unverified due the TLS failure.

## Runtime/deployment boundary

- Dashboard binding accepts loopback addresses only and defaults to `127.0.0.1`; there is no authentication. Do not expose it to a shared network.
- The dashboard is read-only and has no execution route. Provider smoke-test entrypoints are subject to the live authorization gate; this audit did not invoke them.
- No production deployment, clean-machine install, or network exposure test was performed.

## Readiness

Suitable only for a controlled offline engineering demonstration on a researcher workstation, with the noted Python and historical-integrity limitations. Not ready for research execution, public deployment, or a claim of complete reproducibility.
