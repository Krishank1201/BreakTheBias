# Provider Configuration Readiness
- **Adapters:** `providers/groq_provider.py`, `providers/gemini_provider.py`, `providers/config.py`.
- **Dependencies:** `PyYAML>=6.0` and `python-dotenv` are installed in `.venv`. `google-genai>=1.0.0` (declared in `pyproject.toml:13`) is **not** installed in `.venv` (PyPI connection timed out).
- **Credentials:** `.env` is gitignored; no live provider calls were made.
