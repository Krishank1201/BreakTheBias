# Test Infrastructure Audit

## Baseline State (Prompt 1)

- **Total tests**: 300 (`282 passed`, `1 skipped`, `17 failed`).
- **Failure breakdown**:
  - **14** `tests/test_dashboard.py` HTTP tests failed due to sandbox proxy blocking direct IP access (`127.0.0.1`) with `Direct IP access is not allowed`.
  - **3** governance/closure tests failed due to unresolved historical manifest and provenance hash discrepancies (`PHASE_5_FINAL_COMPLETION_AUDIT.md`, `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`).
  - **Test-induced mutation**: `tests/test_phase5_closure_package.py::test_source_artifacts_unchanged` invoked `scripts/validate_phase5_closure_package.py:main()`, which unconditionally wrote its validation result back into `docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json`.

## Root Causes & Remediations

1. **Non-destructive closure validation**: Refactored `scripts/validate_phase5_closure_package.py` to provide `validate_package(out_dir=..., root=..., write_manifest=False)` so read-only validation never mutates manifests. Updated `tests/test_phase5_closure_package.py` to build and validate temporary packages in `TemporaryDirectory()` and guard all protected historical files with `ProtectedArtifactGuard`.
2. **In-process dashboard HTTP testing**: Replaced `HTTPServer` + `urllib.request.urlopen` calls in `tests/test_dashboard.py` with an in-memory socket/stream transport (`_InMemorySocket` + `http.client.HTTPResponse`) that exercises the exact `BaseHTTPRequestHandler` subclasses (`_research_dashboard_handler`, `_legacy_dashboard_handler`) without network sockets or proxy interference.
3. **Provider SDK import isolation**: Made `groq` (`providers/groq_provider.py`) and `google-genai` (`providers/gemini_provider.py`) optional at import time while preserving fail-closed `authorize_live_execution(...)` enforcement and raising a clear `ProviderError(..., "missing_dependency")` if a missing SDK is actually constructed.
4. **Protected artifact guard**: Added `tests/helpers/protected_artifacts.py` (`ProtectedArtifactGuard`) and `tests/test_non_destructive_framework.py`.
