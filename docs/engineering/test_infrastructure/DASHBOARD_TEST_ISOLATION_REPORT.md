# Dashboard Test Isolation Report

## Problem

All 14 HTTP endpoint tests in `tests/test_dashboard.py` failed in the sandboxed environment because `urllib.request.urlopen("http://127.0.0.1:<port>/...")` routed loopback traffic through the sandbox HTTP proxy, returning `Direct IP access is not allowed`.

## Solution

Replaced loopback socket + `urllib.request.urlopen` calls in `tests/test_dashboard.py` with an in-process transport (`_InMemorySocket`, `_FakeHTTPResponseSocket`, `_dispatch`, `_get_result`) that feeds raw HTTP/1.1 requests directly into `dashboard.app._research_dashboard_handler` and `dashboard.app._legacy_dashboard_handler` and parses the emitted HTTP response using `http.client.HTTPResponse`.

## Preserved Assertions

All security, routing, and contract assertions remain intact:
- `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, no `Python` in `Server` header.
- `404` (`API_ROUTE_NOT_FOUND`, `ROUTE_NOT_FOUND`).
- `400` (`INVALID_FILTER_VALUE`, `FILTER_VALUE_TOO_LONG`, `INVALID_QUERY_PARAMETER`, `DUPLICATE_QUERY_PARAMETER`, `INVALID_QUERY`).
- `414` (`REQUEST_TOO_LARGE`).
- `405` (`METHOD_NOT_ALLOWED`, `Allow: GET`) across `POST`, `PUT`, `PATCH`, `DELETE`, `OPTIONS`, `HEAD`, `TRACE`, `BREW`.
- `500` (`RESEARCH_DATA_INVALID`, `INTERNAL_ERROR`) without path, secret, or exception leakage.
- Fail-closed verification (`phase7_status == "UNAUTHORIZED"`, `execution_authorized is False`, `/api/execute` blocked).
- Non-loopback bind rejection (`test_research_dashboard_refuses_non_loopback_bind`).
