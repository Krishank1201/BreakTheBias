# Performance and Reliability Report

## Environment and method

Measurements were taken on Windows using the repository's available Python 3.10.11 runtime and local loopback/dashboard fixtures. They are small engineering observations, not production benchmarks. No external service was used. Timing figures are medians unless stated otherwise.

## Measurements

| Workload | Observed |
|---|---:|
| Dashboard state load | 24.39 ms |
| Dashboard filter | 0.03 ms |
| Dashboard render | 39.56 ms |
| Loopback `/api/research`, 12 requests | 65.18 ms median; 968,832-byte response |
| Synthetic JSONL load, 10,000 records / 3.02 MB | 963.29 ms; approximately 10,381 records/s |
| Offline PM dry-run, 66 requests, 5 repeats | 27.15 ms median |
| Synthetic 1,000-task checkpoint save | 3.43 ms |
| Synthetic 1,000-task checkpoint load | 0.99 ms |
| Synthetic 1,000-task resume | 0.36 ms |

These are local timings from this workspace and should not be extrapolated to production datasets, shared hosts, or other hardware. A stable repeated-request process-memory measurement was not captured; memory behavior remains unquantified.

## Reliability observations

- Checkpoint/recovery behavior was exercised with synthetic task state.
- Reproducibility tests cover corruption detection, duplicate-success prevention, immutable prompt archives, and safe path handling.
- Repeated mock PM workflow execution remained deterministic in the tested fixture.
- Dashboard APIs have input-size and filter validation and return safe structured errors for malformed/missing sources.
- Full-suite reliability remains limited by one pre-existing historical integrity failure; see the existing [regression test execution matrix](../regression_audit/TEST_EXECUTION_MATRIX.csv).
