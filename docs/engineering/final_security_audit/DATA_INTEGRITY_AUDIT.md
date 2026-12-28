# Data Integrity Audit

All checks were read-only. No candidate profile, reviewer judgment, historical execution, quarantine issue, disposition, or manifest was modified.

## Structural checks

| Data set/check | Observed |
|---|---:|
| Synthetic candidate profiles | 6 unique IDs |
| Evidence records | 24 unique IDs |
| PM rubric criteria | 8 |
| Conditions | 10 |
| Tournament permutations | 6 |
| Eligible execution set | 25 executions; 200 review/criterion records |
| Quarantined set | 34 executions; 101 issues |
| Eligible/quarantine overlap | 0 |
| Quarantine human decisions completed | 0 |
| Persisted stress tests | 13; all `NOT_EXECUTED` |
| Cross-model comparisons | `PROPOSED_NOT_EXECUTED` |

Candidate/evidence mappings and criterion mappings passed existing asset validators. Evidence status values and mock scoring/output validation were checked in the offline workflow. The deterministic mock fixture produced score 70.0 with 1.0 evidence coverage; this is a fixture assertion, not a research finding.

Four historical JSONL files contained 90 rows total. The read-only audit found no malformed lines, missing execution IDs, or duplicate execution IDs within those files. Quarantine forensic and adjudication validators reported no eligible-data overlap and no eligibility changes.

## Separation and interpretation

Eligible, historical, and quarantined records are presented separately. Quarantined records are not silently included in eligible analytics. Historical rows and counts are retained as historical data; dashboard visibility does not imply validation or approval. No records were added to create empirical findings.

## Constraints

The known Reviewer 4 and dependent closure hash mismatches remain. This audit does not repair or reinterpret them. Detailed historical provenance findings and human approvals required are in the [provenance reconciliation investigation](../../research_redesign/governance/provenance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md).
