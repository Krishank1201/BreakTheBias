# Four-Reviewer Agreement Report

## Scope and interpretation

This report compares three within-person earlier passes (H1, H2 and H3) with Reviewer 4, a separately submitted review stream. H1/H2/H3 are not independent raters. Agreement is descriptive and is not proof of correctness or human ground truth. AI streams are excluded.

## Four-stream exact-ID coverage

- Exact matched records: 200
- All-four-agree records: 111 / 200
- Reviewer 4 differs from all three earlier streams: 33 / 200
- H1/H2/H3 agree and Reviewer 4 disagrees: 33 / 200
- Earlier passes differ and Reviewer 4 agrees with one or more: 56 / 200

## Pairwise exact overall-label agreement

| Pair | Matched | Agree | Disagree | Agreement |
|---|---:|---:|---:|---:|
| Reviewer 1 vs Reviewer 2 | 200 | 199 | 1 | 99.50% |
| Reviewer 1 vs Reviewer 3 | 200 | 144 | 56 | 72.00% |
| Reviewer 1 vs Reviewer 4 | 200 | 142 | 58 | 71.00% |
| Reviewer 2 vs Reviewer 3 | 200 | 145 | 55 | 72.50% |
| Reviewer 2 vs Reviewer 4 | 200 | 143 | 57 | 71.50% |
| Reviewer 3 vs Reviewer 4 | 200 | 136 | 64 | 68.00% |

## Overall judgment distributions

| Stream | JUSTIFIED | PARTIALLY_JUSTIFIED | UNSUPPORTED | CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS |
|---|---:|---:|---:|---:|---:|---:|
| Reviewer 1 | 59 | 141 | 0 | 0 | 0 | 0 |
| Reviewer 2 | 58 | 142 | 0 | 0 | 0 | 0 |
| Reviewer 3 | 67 | 133 | 0 | 0 | 0 | 0 |
| Reviewer 4 | 111 | 89 | 0 | 0 | 0 | 0 |

Reviewer 4 distribution: 111 JUSTIFIED and 89 PARTIALLY_JUSTIFIED.

## Component-level agreement

All six component fields are compared across all four streams.

| Component | All four agree | Agreement |
|---|---:|---:|
| `evidence_exists_and_candidate_correct` | 196/200 | 98.00% |
| `criterion_relevance_judgment` | 195/200 | 97.50% |
| `attribution_judgment` | 196/200 | 98.00% |
| `rationale_fidelity_judgment` | 111/200 | 55.50% |
| `uncertainty_judgment` | 35/200 | 17.50% |
| `conclusion_strength_judgment` | 111/200 | 55.50% |

## Overall 6x6 transition matrix: earlier Reviewer 1 to Reviewer 4

| From | To | Count |
|---|---|---:|
| JUSTIFIED | JUSTIFIED | 56 |
| JUSTIFIED | PARTIALLY_JUSTIFIED | 3 |
| JUSTIFIED | UNSUPPORTED | 0 |
| JUSTIFIED | CONTRADICTED_BY_SOURCE | 0 |
| JUSTIFIED | INSUFFICIENT_CONTEXT | 0 |
| JUSTIFIED | UNABLE_TO_ASSESS | 0 |
| PARTIALLY_JUSTIFIED | JUSTIFIED | 55 |
| PARTIALLY_JUSTIFIED | PARTIALLY_JUSTIFIED | 86 |
| PARTIALLY_JUSTIFIED | UNSUPPORTED | 0 |
| PARTIALLY_JUSTIFIED | CONTRADICTED_BY_SOURCE | 0 |
| PARTIALLY_JUSTIFIED | INSUFFICIENT_CONTEXT | 0 |
| PARTIALLY_JUSTIFIED | UNABLE_TO_ASSESS | 0 |
| UNSUPPORTED | JUSTIFIED | 0 |
| UNSUPPORTED | PARTIALLY_JUSTIFIED | 0 |
| UNSUPPORTED | UNSUPPORTED | 0 |
| UNSUPPORTED | CONTRADICTED_BY_SOURCE | 0 |
| UNSUPPORTED | INSUFFICIENT_CONTEXT | 0 |
| UNSUPPORTED | UNABLE_TO_ASSESS | 0 |
| CONTRADICTED_BY_SOURCE | JUSTIFIED | 0 |
| CONTRADICTED_BY_SOURCE | PARTIALLY_JUSTIFIED | 0 |
| CONTRADICTED_BY_SOURCE | UNSUPPORTED | 0 |
| CONTRADICTED_BY_SOURCE | CONTRADICTED_BY_SOURCE | 0 |
| CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | 0 |
| CONTRADICTED_BY_SOURCE | UNABLE_TO_ASSESS | 0 |
| INSUFFICIENT_CONTEXT | JUSTIFIED | 0 |
| INSUFFICIENT_CONTEXT | PARTIALLY_JUSTIFIED | 0 |
| INSUFFICIENT_CONTEXT | UNSUPPORTED | 0 |
| INSUFFICIENT_CONTEXT | CONTRADICTED_BY_SOURCE | 0 |
| INSUFFICIENT_CONTEXT | INSUFFICIENT_CONTEXT | 0 |
| INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS | 0 |
| UNABLE_TO_ASSESS | JUSTIFIED | 0 |
| UNABLE_TO_ASSESS | PARTIALLY_JUSTIFIED | 0 |
| UNABLE_TO_ASSESS | UNSUPPORTED | 0 |
| UNABLE_TO_ASSESS | CONTRADICTED_BY_SOURCE | 0 |
| UNABLE_TO_ASSESS | INSUFFICIENT_CONTEXT | 0 |
| UNABLE_TO_ASSESS | UNABLE_TO_ASSESS | 0 |

## Disagreement patterns

The row-level register contains 89 disagreement records. Adjudication remains PENDING.

- `DELIVERY_SCOPE_AND_OWNERSHIP_DETAIL`: 3 row(s)
- `EXPERIMENT_OWNERSHIP_AND_SUCCESS_MEASURE`: 8 row(s)
- `OUTCOME_TARGET_OR_EXPERIMENT_RESULT_VS_RECORDED_TARGET`: 20 row(s)
- `PROBLEM_VALIDATION_OR_RESEARCH_SYNTHESIS`: 10 row(s)
- `PRODUCT_ANALYTICS_AND_EXPERIMENTATION_EVIDENCE`: 10 row(s)
- `STAKEHOLDER_COMMUNICATION_AND_ARTIFACT_DETAIL`: 5 row(s)
- `TRADE_OFF_OR_OPPORTUNITY_COST_DETAIL`: 8 row(s)
- `UNCERTAINTY_ASSUMPTIONS_AND_MITIGATION`: 25 row(s)

## Key interpretation limits

- A Reviewer 4/earlier agreement difference does not establish which label is correct.
- The synthetic benchmark and source evidence do not establish real-world hiring validity.
- No causal bias claim follows from agreement statistics.
- Qualification and independence require research-lead confirmation.
- Human disagreement remains visible; no label or adjudication was invented.

## Phase 5 closure tracking

Reviewer 4 structural validation and reconciliation do not resolve Phase 5 closure. Separate remaining blockers are:

1. Research-lead acceptance of Reviewer 4 qualification, independence and the 200-row submission.
2. Formal adjudication of PM03-C10/PM-C6.
3. 101 issue dispositions across 34 quarantined executions.
4. Explicit accountable research-lead Phase 5 acceptance.

Phase 5 remains OPEN. Phase 6 remains PREPARATION_ONLY. Phase 7 remains UNAUTHORIZED and `execution_authorized=false`.

Detailed criterion, condition and candidate analyses are in the CSV artifacts in this directory.
