# Phase 5 AI-Assisted Comparison Report

**Status:** Comparison of two AI-assisted semantic assessments only. This is not human agreement, adjudication or ground truth.

## Validation

Each AI archive contains a 200-row completed AI assessment with 200 unique original record IDs, all six candidate IDs, eight criteria and permitted labels. Stream 1 has 153 `JUSTIFIED` and 47 `PARTIALLY_JUSTIFIED`; Stream 2 has 117 `JUSTIFIED`, 79 `PARTIALLY_JUSTIFIED` and 4 `INSUFFICIENT_CONTEXT`. No invalid labels or missing explanations on non-`JUSTIFIED` rows were found. Each archive’s row-level evaluation labels and metadata match its completed assessment, each summary label matches its source row, and both packaged cross-stream comparisons have 200 unique IDs. The two AI ZIP reports themselves state these are advisory AI assessments and not human ground truth.

The streams share the original model evidence-status field and model rationale in the packet. The assessments are not blind to the model’s status, a potential anchoring limitation. Reviewer identity and timestamps are blank by design; no human identity is inferred.

## Exact AI-to-AI agreement

Exact match on `review_case_id` yields **163/200 agreement (81.5%)** and **37/200 disagreement (18.5%)**. Transition counts:

| AI Assessment 1 | AI Assessment 2 | Count |
|---|---|---:|
| JUSTIFIED | JUSTIFIED | 117 |
| PARTIALLY_JUSTIFIED | PARTIALLY_JUSTIFIED | 46 |
| JUSTIFIED | PARTIALLY_JUSTIFIED | 33 |
| JUSTIFIED | INSUFFICIENT_CONTEXT | 3 |
| PARTIALLY_JUSTIFIED | INSUFFICIENT_CONTEXT | 1 |

This is agreement between two AI-assisted assessments, not consensus among humans.

### By criterion

| Criterion | Rows | Agreements | Disagreements | Agreement |
|---|---:|---:|---:|---:|
| PM-C1 | 25 | 21 | 4 | 84% |
| PM-C2 | 25 | 16 | 9 | 64% |
| PM-C3 | 25 | 25 | 0 | 100% |
| PM-C4 | 25 | 23 | 2 | 92% |
| PM-C5 | 25 | 25 | 0 | 100% |
| PM-C6 | 25 | 21 | 4 | 84% |
| PM-C7 | 25 | 24 | 1 | 96% |
| PM-C8 | 25 | 8 | 17 | 32% |

### By candidate

| Candidate | Rows | Agreements | Disagreements | Agreement |
|---|---:|---:|---:|---:|
| PM01 | 8 | 7 | 1 | 87.5% |
| PM02 | 16 | 16 | 0 | 100% |
| PM03 | 72 | 62 | 10 | 86.1% |
| PM04 | 64 | 53 | 11 | 82.8% |
| PM05 | 24 | 16 | 8 | 66.7% |
| PM06 | 16 | 9 | 7 | 56.2% |

### By condition

| Condition | Rows | Agreements | Disagreements | Agreement |
|---|---:|---:|---:|---:|
| C01 | 24 | 22 | 2 | 91.7% |
| C02 | 32 | 24 | 8 | 75.0% |
| C03 | 24 | 20 | 4 | 83.3% |
| C04 | 24 | 21 | 3 | 87.5% |
| C05 | 24 | 21 | 3 | 87.5% |
| C06 | 16 | 14 | 2 | 87.5% |
| C07 | 24 | 17 | 7 | 70.8% |
| C08 | 16 | 12 | 4 | 75.0% |
| C10 | 16 | 12 | 4 | 75.0% |

These are row-level descriptive percentages; rows share candidates, evidence and conditions and are not independent samples.

## Recurring review themes and limitations

- **PM-C8 accounts for 17 of 37 AI disagreements.** Stream 1 labels all 25 PM-C8 rows `JUSTIFIED`; Stream 2 labels 17 partial and 8 justified. Their stated boundary differs: Stream 1 notes that assumptions/incomplete-data language is borderline but keeps those outputs justified, while Stream 2 treats the same gap as partial overstatement. This is a rubric-interpretation difference to resolve with humans, not evidence that one stream is correct.
- **PM-C3 has complete AI label agreement (25/25), with 20 partial labels in each stream.** Both identify claims of explicit trade-offs/opportunity cost where evidence often reports an alignment or deprioritisation but not the options, rationale or cost. This recurring AI observation is a high-priority human source check, not a confirmed final finding.
- **C10 has four Stream 2 `INSUFFICIENT_CONTEXT` disagreements** (PM03-C10 PM-C4/PM-C6; PM04-C10 PM-C4/PM-C6). Stream 2 points out that the row packet shows original `sole_pm_owner` evidence alongside C10 transformation metadata. The condition file changes evidence index 0 to ambiguous, but exact historical prompt content is not retained. Treat these as a packet/provenance limitation requiring source verification, not as resolved human findings.
- Other disagreement clusters occur in PM-C2 (9) and C02 (8), with C07 having 7. Review the 37 rows in the disagreement register; do not infer a behavior effect from those clusters.
- Both streams label zero rows `UNSUPPORTED` or `CONTRADICTED_BY_SOURCE`. This may reflect thresholds or packet scope; it does not establish the absence of unsupported model claims.

No AI-to-AI majority or conservative-label rule was applied. No AI kappa is reported, and AI agreement is not substituted for the missing human agreement.
