# Round 3 — Evaluation Consistency Report

Verified consistency across candidate profile, evidence records, criterion scores, evidence statuses, recommendations, human-review flags, and stored evaluation records (`experiments/offline_candidate_evaluation.py` + `experiments/local_evaluation_store.py`).

## Verified Safeguards
- **Fail-closed unvalidated-evidence rejection**: During our first E2E loopback attempt (only `PM-C1` validated), `/api/evaluation/submit` **rejected** unvalidated `PM-C2..PM-C7` with HTTP **`422`** (`UNVALIDATED_ACCEPTED_EVIDENCE`, `EVIDENCE_STATUS_MISMATCH`, `SCORE_NOT_ALLOWED_FOR_INSUFFICIENT_EVIDENCE`, `INSUFFICIENT_EVIDENCE_HAS_REFERENCES`), returning `overall_recommendation: null` and keeping `#eval-save` **hidden**.
- **Missing evidence never silently becomes zero**: `PM-C8` submitted as `INSUFFICIENT_EVIDENCE` with `raw_score: null` stayed **`null`** in the returned backend payload.
- **No fabricated/stale UI state**: All displayed outputs are parsed directly from live backend responses (`/api/evaluation/validate-claims`, `/api/evaluation/submit`, `/api/evaluation/saved`).
- **Automated coverage**: Covered by `tests/test_offline_candidate_evaluation_service.py`, `tests/test_defence_*.py`, and `tests/test_dashboard.py` inside the `263 passed, 1 skipped` engineering run.
