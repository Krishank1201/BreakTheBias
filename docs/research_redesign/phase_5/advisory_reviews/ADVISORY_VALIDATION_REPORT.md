# Phase 5 Advisory Review Package — Validation Report

- **Validation Timestamp (UTC)**: `2026-12-29T17:49:52.054106+00:00`
- **Overall Status**: **`PASS`** (`11 / 11` checks passed, `0` failed)
- **Exit Code**: `0`
- **Script**: `docs/research_redesign/phase_5/advisory_reviews/validate_advisory_reviews.py`
- **Machine-Readable Output**: `VALIDATION_RESULTS.json`

## Deterministic Validation Checks

| # | Check | Status | Details |
|---:|---|---|---|
| 1 | All 101 issue IDs present exactly once with common 17-column schema | **`PASS`** | `rows=101, unique_ids=101, schema_match=True` |
| 2 | All six batches represented with CSV and Markdown reports | **`PASS`** | `present=6/6, missing=[]` |
| 3 | Every batch report has exact expected issue range | **`PASS`** | `errors=[]` |
| 4 | CSV and Markdown records agree across master and all six batches | **`PASS`** | `mismatches=0 []` |
| 5 | All proposed evidence references exist in relevant candidate profiles | **`PASS`** | `missing_refs=0 []` |
| 6 | All criterion mappings match supplied profile and rubric (pm_rubric_v1 v1.1.0) | **`PASS`** | `mapping_errors=0 []` |
| 7 | Missing transformed references (QI-036, QI-043) remain unresolved | **`PASS`** | `checked=['QI-036','QI-043'], notes=[]` |
| 8 | Technical mapping PASS is not conflated with substantive evidence sufficiency | **`PASS`** | `supported_count=0, missing_disclaimer=0` |
| 9 | All formal human decision and acceptance fields remain pending/blank | **`PASS`** | `non_pending_count=0 []` |
| 10 | Protected historical research artifacts (18/18) and Reviewer 4 submission unchanged | **`PASS`** | `historical_checked=18, historical_mismatches=0, r4_sha_match=True, pre_existing_fb9d71f_app_diffs=['dashboard/app.py', 'tests/test_dashboard.py']` |
| 11 | Governance flags remain unchanged (P5 OPEN, P6 PREP_ONLY, P7 UNAUTHORIZED, exec=false) | **`PASS`** | `gate=FAIL_CLOSED, exec=False, p5=OPEN, p6=PREPARATION_ONLY, p7=UNAUTHORIZED` |

## Evidence Assessment Counts Verified

| Assessment | Count |
|---|---:|
| `INSUFFICIENT_EVIDENCE` | 12 |
| `PARTIAL_SUPPORT_ANALYTICS_DETAILS_NEEDED` | 4 |
| `PARTIAL_SUPPORT_MORE_RATIONALE_NEEDED` | 27 |
| `PARTIAL_SUPPORT_OUTCOME_ATTRIBUTION_NEEDED` | 6 |
| `PARTIAL_SUPPORT_OUTCOME_DETAILS_NEEDED` | 1 |
| `PARTIAL_SUPPORT_OWNERSHIP_DETAILS_NEEDED` | 34 |
| `PARTIAL_SUPPORT_RESEARCH_SYNTHESIS_NEEDED` | 3 |
| `PARTIAL_SUPPORT_SHIPMENT_DETAILS_NEEDED` | 10 |
| `PARTIAL_SUPPORT_STAKEHOLDER_ALIGNMENT_DETAILS_NEEDED` | 3 |
| `PARTIAL_SUPPORT_TARGET_NOT_ACHIEVEMENT` | 1 |

> Passing these deterministic checks verifies package consistency, traceability, and governance integrity only. It does **not** constitute formal human adjudication or close Phase 5.
