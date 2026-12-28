# Dashboard API Error Contract

## Error body

All application-level API errors use JSON with this shape:

```json
{
  "error": {
    "code": "INVALID_FILTER_VALUE",
    "message": "One or more filter values are not recognized."
  }
}
```

The response does not include exception text, stack traces, filesystem paths, secrets, or environment-variable values. Codes are stable identifiers; clients should branch on `error.code`, not message wording.

## Status and codes

| HTTP | Code | When returned |
|---|---|---|
| 400 | `BAD_REQUEST` | Malformed HTTP request |
| 400 | `INVALID_QUERY` | Malformed percent escape or invalid query encoding/syntax |
| 400 | `INVALID_QUERY_PARAMETER` | Unknown `/api/filter` parameter |
| 400 | `DUPLICATE_QUERY_PARAMETER` | A filter parameter occurs more than once |
| 400 | `INVALID_QUERY_VALUE` | A filter contains a control character |
| 400 | `INVALID_FILTER_VALUE` | An enum filter is not a value in repository-backed data |
| 400 | `FILTER_VALUE_TOO_LONG` | Filter or search exceeds its value-length limit |
| 400 | `UNEXPECTED_QUERY_PARAMETERS` | Query string supplied to a route that accepts none |
| 404 | `API_ROUTE_NOT_FOUND` | Unknown route under `/api/` |
| 404 | `ROUTE_NOT_FOUND` | Unknown application route, including legacy routes |
| 405 | `METHOD_NOT_ALLOWED` | Any method other than GET; response includes `Allow: GET` |
| 414 | `REQUEST_TOO_LARGE` | Request target exceeds the configured bound |
| 500 | `RESEARCH_DATA_INVALID` | Malformed/unreadable research source or invalid source shape |
| 500 | `INTERNAL_ERROR` | Unexpected server-side failure |
| 500+ | `HTTP_REQUEST_REJECTED` | Other HTTP protocol errors rejected by the handler |

HEAD is treated as unsupported and returns 405 with no body, as required by HTTP HEAD response semantics.

## Routes and query parameters

| Route | Method | Query parameters | Success type |
|---|---|---|---|
| `/` | GET | None | `text/html; charset=utf-8` |
| `/api/research` | GET | None | JSON |
| `/api/filter` | GET | `candidate`, `criterion`, `condition`, `status`, `review_pass`, `evidence_status`, `search` | JSON |
| `/export/executions.jsonl` | GET | None; legacy dashboard only | NDJSON |
| `/export/metrics.json` | GET | None; legacy dashboard only | JSON |
| `/export/comparisons.csv` | GET | None; legacy dashboard only | CSV |
| `/export/summary.json` | GET | None; legacy dashboard only | JSON |

Filter query strings are limited to 4,096 bytes and request targets to 8,192 bytes. Enum values are at most 80 characters; search is at most 200 characters. Duplicate and unknown query parameters are rejected. Blank enum values mean no filter.

An empty repository/data directory is represented as an empty state, with source-availability booleans in `/api/research`. Malformed JSON/JSONL is not rendered as a partial successful research response.

## Response headers

Responses use `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and a same-origin Content Security Policy. Error responses always use UTF-8 JSON.
