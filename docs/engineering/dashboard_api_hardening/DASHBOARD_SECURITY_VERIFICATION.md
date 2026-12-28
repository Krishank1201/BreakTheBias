# Dashboard Security Verification

## Scope

Verified the research and legacy dashboard HTTP handlers, filter parsing, source-data error behavior, read-only controls, and relationship to the Phase 7 authorization gate. Tests used local loopback HTTP servers and repository fixtures. No provider SDK request was made.

## Findings and controls

| Area | Verification |
|---|---|
| Route allowlist | Only the research routes and legacy root/exports are served; unknown paths return JSON 404 |
| HTTP methods | GET only; POST, PUT, PATCH, DELETE, OPTIONS, HEAD, TRACE, and an unknown method return 405 with `Allow: GET` |
| Input limits | Request target, query length, field count, value length, duplicate keys, malformed escapes, control characters, unknown parameters, and enum values are checked |
| Data handling | Missing data yields explicit empty-state/source-availability metadata; malformed JSON/JSONL fails with a generic structured data error |
| Error disclosure | Tests inject an exception containing a temporary path and API-key-like string; response excludes path, secret, and exception class |
| Read-only behavior | GET and rejected methods create no files in an empty temporary repository; source files are not changed |
| Execution boundary | No dashboard route is registered for execution; unknown execution routes are 404 and mutation methods are 405 |
| Authorization | Dashboard reports Phase 7 unauthorized and orchestration execution disabled; authorization configuration bytes remain unchanged |
| Network exposure | Both dashboard servers continue to refuse non-loopback bind hosts |
| Response hardening | No-store, nosniff, frame/referrer policy, CSP, and non-versioned Server header are applied |

## Authorization state

- Phase 5: `OPEN`.
- Phase 6: `PREPARATION_ONLY`.
- Phase 7: unauthorized.
- `execution_authorized=false`.

No human judgments, historical results, quarantine records, or provenance manifests were changed. No live experiment or provider call was made.

## Test evidence

`python -m pytest tests/test_dashboard.py tests/test_live_execution_authorization.py -q`: **35 passed**.

The live authorization regression suite continues to cover direct runner/provider attempts independently of the dashboard. No full-suite or browser automation run was performed for this sprint.

## Residual security constraints

- The dashboard has no authentication. Keep the listener bound to loopback; do not expose it on a shared network.
- The research API includes repository-backed research records. Keep access limited to the local researcher workstation.
- The CSP permits inline scripts/styles because the existing dashboard is a single generated HTML document; server-side data is HTML-escaped and script JSON serialization remains escaped.
