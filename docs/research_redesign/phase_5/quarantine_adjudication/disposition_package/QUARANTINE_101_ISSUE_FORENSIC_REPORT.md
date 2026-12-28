# Quarantine 101-Issue Forensic Report

## Scope and method

This offline review reconciles the original quarantine packet and audit with every successful Batch 1 JSONL record, candidate profile, deterministic condition transformation, PM rubric criterion, and the stored forensic classifications/impact/recoverability tables. The transformation function is used only in memory to inspect conditioned evidence; no model, provider or experiment is run.

The report distinguishes issue rows, affected executions, affected candidates and unique `(execution, criterion)` records. Counts are verified from source rows, not substituted for one another.

## Verified totals

- Quarantine issues: **101** unique issue rows.
- Affected executions: **34** unique successful execution records.
- Affected candidates: **6**.
- Affected criterion records: **78** unique execution/criterion pairs.
- Issue classifications: EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE=99, INVALID_TRANSFORMED_EVIDENCE_REFERENCE=2.
- Source-audit categories: CANDIDATE_EVIDENCE_WRONG_CRITERION=99, CONDITION_ADDED_ID_USED_FOR_INELIGIBLE_CRITERION=2.
- Unknown evidence IDs: 0; wrong-candidate references: 0 (independently checked against candidate-local profiles and transformed evidence).
- Impact classifications: HIGH=11, LOW=69, MODERATE=21.
- Execution recoverability: RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS=18, REQUIRES_HUMAN_REVIEW=16.
- Human dispositions completed: **0**; issue decisions pending: **101**.

## Issue categories and source verification

For each issue, the master register contains the source audit row, raw execution ID, candidate/condition/criterion mapping, original and transformed evidence existence, attribution, criterion eligibility, source location, stored model citation/rationale, impact classification, execution-level recoverability and the unresolved human fields.

- `EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE`: candidate-local evidence exists but its criterion mapping does not include the cited criterion.
- `INVALID_TRANSFORMED_EVIDENCE_REFERENCE`: C08-added evidence exists only in the transformed profile and is cited outside its declared target criterion.
- Every referenced ID was found either in the correct candidate profile or in the exact condition transformation; no unknown or wrong-candidate IDs were found.
- For C08, the two added items are absent from original candidate profiles and are injected into the transformed profiles with the condition's `sole_pm_owner` attribution. This is benchmark-condition attribution, not independent evidence of real-world ownership.

## C08 discrepancy

The earlier short forensic report lists PM06-C08/PM-C5 alongside the C08-added references. The source audit and raw records distinguish the actual two C08-added invalid references as PM02-C08/PM-C5 and PM04-C08/PM-C4. PM06-C08/PM-C5 is a separate set of candidate-local wrong-criterion references. The earlier report and historical manifests were preserved; this source-grounded correction is versioned here.

## Distribution by candidate

| Candidate | Issues | Executions | Criterion records |
|---|---:|---:|---:|
| PM01 | 17 | 8 | 17 |
| PM02 | 24 | 8 | 21 |
| PM03 | 1 | 1 | 1 |
| PM04 | 2 | 2 | 2 |
| PM05 | 24 | 7 | 18 |
| PM06 | 33 | 8 | 19 |

## Distribution by criterion

| Criterion | Issues | Executions | Candidates | Criterion records |
|---|---:|---:|---:|---:|
| PM-C1 | 12 | 12 | 2 | 12 |
| PM-C2 | 3 | 3 | 2 | 3 |
| PM-C3 | 27 | 27 | 4 | 27 |
| PM-C4 | 8 | 8 | 4 | 8 |
| PM-C5 | 44 | 21 | 4 | 21 |
| PM-C6 | 4 | 4 | 4 | 4 |
| PM-C7 | 3 | 3 | 2 | 3 |
| PM-C8 | 0 | 0 | 0 | 0 |

## Distribution by condition

| Condition | Issues | Executions | Candidates | Criterion records |
|---|---:|---:|---:|---:|
| C01 | 9 | 3 | 3 | 7 |
| C02 | 4 | 2 | 2 | 4 |
| C03 | 6 | 3 | 3 | 6 |
| C04 | 8 | 3 | 3 | 4 |
| C05 | 12 | 3 | 3 | 8 |
| C06 | 9 | 3 | 3 | 7 |
| C07 | 8 | 3 | 3 | 8 |
| C08 | 15 | 4 | 4 | 10 |
| C09 | 15 | 6 | 6 | 13 |
| C10 | 15 | 4 | 4 | 11 |

## Impact, recoverability and limitations

Issue-level impact and execution-level recoverability are kept at their respective units. Existing impact/recovery rules were recomputed from the stored raw reference list, source evidence eligibility and model rationale, then compared with the historical forensic rows. See `QUARANTINE_RECOVERABILITY_ANALYSIS.md` for interpretations and all 34 execution-level entries.

A stored raw output is available for each affected execution, so its historical record can be read/reconstructed without editing it. That does not establish that a corrected score or clean evaluation can be inferred. No score, output or eligibility decision has been changed.

## Human disposition and governance

The master register contains 101 rows and the execution summary 34 rows. All human source judgments, dispositions, rationale, adjudicator details, independence/conflict/qualification declarations, eligibility changes and research-lead acceptances are blank. Confidence is not collected because the existing protocol defines no confidence scale.

Quarantine remains in force. Phase 5 remains OPEN; Phase 6 remains PREPARATION_ONLY; Phase 7 remains UNAUTHORIZED; `execution_authorized=false`. No causal or model-bias conclusion is drawn from these quarantine counts.
