# Dashboard API Test Results

## Command

```text
python -m pytest tests/test_dashboard.py tests/test_live_execution_authorization.py -q
```

## Result

**35 passed**.

Tests ran against local HTTPServer instances and offline repository/test fixtures. No live provider calls were made.

## Covered behaviors

- Valid `/api/research` response and security/cache headers.
- Valid repository-backed filters and preserved eight dashboard section anchors.
- Unknown API and application routes return JSON 404.
- Unknown query keys, invalid enum values, duplicate keys, malformed escapes, overlong search, and oversized query return structured errors.
- Malformed JSON and JSONL return safe `RESEARCH_DATA_INVALID` responses.
- Missing datasets produce a usable empty state and explicit source-availability flags.
- Unexpected exceptions return generic errors without path, secret, or exception-class leakage.
- Unsupported methods are rejected; HEAD follows no-body semantics.
- Legacy dashboard root/export routes continue to work; unknown legacy routes return 404.
- Empty temporary data remains unchanged by GET and rejected mutation requests.
- Dashboard routes cannot start execution or alter the Phase 7 authorization configuration.
- Non-loopback binding remains rejected.
- Existing live authorization tests still pass alongside dashboard tests.

## Section verification

The dashboard rendering regression test confirms anchors for all eight sections: Overview, Candidate Evaluation, Evidence Explorer, Stress Testing, Cross-Model Comparison, Experiment Orchestration, Research Analytics, and Provenance Explorer. Search and filter behavior is covered by existing research-dashboard tests and the new HTTP filter test.

Browser automation was not run; UI verification here is through rendered HTML assertions and local HTTP integration tests.

## Failures and exclusions

- No failures in the requested dashboard and live-authorization test subset.
- The full Python suite was not run.
- This sprint did not rerun or repair historical Reviewer 4 / Phase 5 provenance validators. Existing provenance issues remain out of scope.
- No historical source, reviewer decision, quarantine record, research result, or authorization artifact was modified.
