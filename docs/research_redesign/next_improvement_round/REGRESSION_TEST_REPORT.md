# Break the Bias — Regression Test Report

| Suite | Baseline (Before Edits) | Post-Implementation | Exit Code | Protected Artifacts |
|---|---:|---:|---:|---|
| Engineering (`--mode engineering`, 34 files, 20 `HISTORICAL_PROVENANCE` excluded) | `260 passed, 1 skipped, 0 failed` (25.88s) | **`261 passed, 1 skipped, 0 failed`** (15.56s) | **`0`** | `unchanged: true` |
| Governance (`--mode governance`, 4 files, 50 excluded) | `33 passed, 0 skipped, 0 failed` (4.79s) | **`33 passed, 0 skipped, 0 failed`** (5.58s) | **`0`** | `unchanged: true` |
| Advisory Review Validator (`validate_advisory_reviews.py`) | `11 / 11 PASS` | **`11 / 11 PASS`** | **`0`** | `18/18 historical + R4 unchanged` |

- Zero test regressions introduced.
- Net change: **+1 new passing UI shell test** (`test_research_dashboard_orange_black_shell_and_tokens`).
- Whitespace check: `git diff --check dashboard/app.py` returned exit code **`0`** (zero trailing whitespace errors).
