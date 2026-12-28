# Security and Reliability Audit

- **Input validation (`dashboard/app.py`)**: Strict query-parameter allowlist, duplicate-key rejection, length limits (`414 REQUEST_TOO_LARGE`, `400 FILTER_VALUE_TOO_LONG`), and malformed JSON/JSONL handling (`500 RESEARCH_DATA_INVALID`). `Verified by automated test`.
- **Error leakage**: `500` responses redact paths, secrets, and exception class names (`tests/test_dashboard.py::test_unexpected_api_errors_do_not_leak_exception_details`). `Verified by automated test`.
- **API boundaries & bind safety**: Loopback-only bind (`0.0.0.0` rejected with `ValueError`); `GET`-only (`POST/PUT/PATCH/DELETE/OPTIONS/HEAD/TRACE/BREW` -> `405 Allow: GET`); `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`. `Verified by automated test`.
- **Secret handling**: `.env` gitignored, `.env.example` blank, `providers/base.py::redact_secrets` masks API keys in error messages. `Verified by source inspection + automated test`.
- **Provider authorization**: `authorize_live_execution` fails closed across `GroqProvider`, `GeminiProvider`, `providers.generate`, and orchestration retries/resumes. `Verified by automated test`.
- **Data mutation risks**: `validate_phase5_closure_package.py` now defaults to `write_manifest=False`, and `ProtectedArtifactGuard` protects historical manifests in tests. `Verified by automated test`.
- **Dependency risks**: `pyproject.toml` uses lower-bounded dependencies (`>=`) rather than a pinned lockfile; `pip check` passes in Python `3.13.2`.
