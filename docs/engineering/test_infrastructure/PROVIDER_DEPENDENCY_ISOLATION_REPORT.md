# Provider Dependency Isolation Report

## Audit Summary

- `providers/groq_provider.py` previously imported `groq` and `Groq` unconditionally at module top level.
- `providers/gemini_provider.py` previously imported `google.genai` and `google.genai.types` unconditionally at module top level.
- `experiments/baseline_runner.py` imports `GroqProvider` at module top level.
- `dashboard/app.py` does not import provider SDKs.

## Changes Applied

- Wrapped top-level `groq` and `google.genai` imports in `try ... except ImportError` fallbacks setting the module references to `None`.
- Added explicit runtime checks in `GroqProvider.__init__` and `GeminiProvider.__init__` **after** `authorize_live_execution(...)`: if the required SDK is `None`, raise `ProviderError(..., error_type="missing_dependency", retryable=False)`.
- Guarded `isinstance(exc, groq.*)` checks in `GroqProvider._classify_error` when `groq is None`.

## Verification

- Offline imports (`dashboard.app`, `experiments.pm_runner`, `evaluation`, `providers`, `providers.groq_provider`, `providers.gemini_provider`) succeed without credentials or live client construction.
- `tests/test_non_destructive_framework.py` verifies both:
  1. Missing SDKs raise `ProviderError(error_type="missing_dependency")` when authorized.
  2. Live provider construction still fails closed when `execution_authorized=false`.
- Installed dependencies in `C:\Users\HPCS\AppData\Local\Temp\BreakTheBias-clean313-20261228` match `pyproject.toml` and pass `pip check`.
