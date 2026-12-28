# Dashboard API Hardening Report

## Summary

Hardened the read-only research dashboard's HTTP boundary while retaining the existing dashboard sections, filters, and legacy exports. The server now accepts GET only, validates filter inputs and request sizes, returns stable JSON errors, and avoids exposing exception details. It remains loopback-only.

## Routes

Research dashboard:

- `GET /` renders the unified dashboard using a single validated state snapshot.
- `GET /api/research` returns research data and source-availability flags.
- `GET /api/filter` accepts only the documented filters and validates enum values against loaded data.
- Unknown API and application routes return distinct structured JSON 404 responses.

Legacy dashboard:

- `GET /` and the four existing `/export/*` routes remain available.
- Unknown routes and unsupported methods no longer fall through to a successful dashboard response.

All mutation methods are rejected. No route calls a model provider, starts an experiment, writes research data, or modifies authorization.

## Input and data handling

- Request targets are limited to 8,192 bytes; filter query strings to 4,096 bytes.
- Duplicate, malformed, unknown, and unsupported query parameters are rejected.
- Filter values are capped at 80 characters; search is capped at 200 characters and rejects control characters.
- Enum filters are checked against repository-backed candidate, criterion, condition, execution-status, and evidence-status values. `review_pass` is limited to H1/H2/H3.
- Empty or absent datasets remain a valid empty-state response, with per-source availability booleans so absence is explicit without exposing filesystem paths.
- Malformed JSON or JSONL results in a structured `RESEARCH_DATA_INVALID` response rather than a partial dashboard that could imply complete results.

## Error safety and response headers

Errors use a stable `{ "error": { "code": "...", "message": "..." } }` JSON envelope. Unexpected exceptions return a generic `INTERNAL_ERROR`; source parse/validation failures use `RESEARCH_DATA_INVALID`. Error text never includes exception strings, local paths, environment values, or stack traces.

Responses set `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and a same-origin Content Security Policy. The `Server` header does not include the Python version. HEAD requests are rejected as unsupported and correctly have no response body.

## Sections and behavior preservation

The existing renderer and its data sources were retained. Regression tests confirm all eight section anchors remain present:

1. Overview
2. Candidate Evaluation
3. Evidence Explorer
4. Stress Testing
5. Cross-Model Comparison
6. Experiment Orchestration
7. Research Analytics
8. Provenance Explorer

Existing search and filter controls remain in place. The API filter contract accepts the existing candidate, criterion, condition, status, review-pass, evidence-status, and search parameters.

## Authorization and data integrity

- Phase 5 remains `OPEN`; Phase 6 remains `PREPARATION_ONLY`; Phase 7 remains unauthorized; `execution_authorized=false`.
- No provider calls, experiment execution, historical output writes, reviewer changes, quarantine changes, or provenance-manifest changes were made.
- The dashboard server still rejects non-loopback bind addresses.

## Validation

`python -m pytest tests/test_dashboard.py tests/test_live_execution_authorization.py -q` passed: **35 passed**.

`git diff --check` passed. The full Python suite was not run for this sprint. Prior historical provenance/manifest validator failures are out of scope and were not altered.

## Remaining limitations

- The service is intentionally unauthenticated and must remain loopback-only.
- Existing metric computations and research limitations are unchanged.
- Browser automation was not run during this sprint; section rendering, API filtering, and error behavior were verified through tests against local HTTP servers.
- A missing dataset yields an empty response with explicit availability flags; callers should inspect those flags before interpreting zero counts as research findings.
