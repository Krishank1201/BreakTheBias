# Phase 5 Four-Stream Reconciliation Report (Reprocessed)

## Reprocessing and sources

This report supersedes the earlier conclusion that both human submissions were blank. That finding was based on older blank-template ZIP packages. The two current repository `*_SUBMISSION.csv` files are authoritative. Earlier reconciliation outputs were copied byte-for-byte to `history/pre_actual_human_submissions/` before regeneration.

## Integrity and coverage

Each stream has 200 matching criterion-level records across PM01–PM06, the nine represented conditions (C01–C08 and C10), and PM-C1–PM-C8. Human SUBMISSION files each contain 200 unique valid judgments and are content-identical to their corresponding WORKING copies. The AI files are preserved inside the original assessment ZIP archives. No duplicates, missing IDs or invalid labels were found.

| Stream | N | JUSTIFIED | PARTIALLY_JUSTIFIED | UNSUPPORTED | CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS |
|---|---:|---:|---:|---:|---:|---:|---:|
| Human Reviewer 1 | 200 | 59 | 141 | 0 | 0 | 0 | 0 |
| Human Reviewer 2 | 200 | 58 | 142 | 0 | 0 | 0 | 0 |
| AI Assessment 1 | 200 | 153 | 47 | 0 | 0 | 0 | 0 |
| AI Assessment 2 | 200 | 117 | 79 | 0 | 0 | 4 | 0 |

## Six exact-ID comparisons

| Pair | Matched | Agree | Disagree | Agreement | Interpretation |
|---|---:|---:|---:|---:|---|
| Human Reviewer 1 vs Human Reviewer 2 | 200 | 199 | 1 | 99.50% | WITHIN_PERSON_PASS_CONSISTENCY |
| Human Reviewer 1 vs AI Assessment 1 | 200 | 94 | 106 | 47.00% | HUMAN_AI_DESCRIPTIVE |
| Human Reviewer 1 vs AI Assessment 2 | 200 | 123 | 77 | 61.50% | HUMAN_AI_DESCRIPTIVE |
| Human Reviewer 2 vs AI Assessment 1 | 200 | 93 | 107 | 46.50% | HUMAN_AI_DESCRIPTIVE |
| Human Reviewer 2 vs AI Assessment 2 | 200 | 123 | 77 | 61.50% | HUMAN_AI_DESCRIPTIVE |
| AI Assessment 1 vs AI Assessment 2 | 200 | 163 | 37 | 81.50% | AI_AI_DESCRIPTIVE |

The 199/200 human pass match is within-person repeat consistency, not independent inter-reviewer agreement. No Cohen's kappa is calculated. Human–AI agreement is descriptive only; AI labels are not human votes.

## Evidence review points

- **PM-C8:** both human passes label all 25 rows PARTIALLY_JUSTIFIED; AI1 labels all 25 JUSTIFIED; AI2 labels 17 PARTIALLY_JUSTIFIED. Preserve this disagreement pattern without inferring cause absent source-level adjudication.
- **PM-C3 trade-offs:** both human passes label all 25 rows PARTIALLY_JUSTIFIED; the AI streams agree on all 25 (20 PARTIALLY_JUSTIFIED, 5 JUSTIFIED). Check whether the evidence and criterion anchors actually support trade-off reasoning; do not infer it from a label.
- **C10 attribution:** the only human pass difference is PM03-C10 / PM-C6. The defined ownership-removal transformation is reflected in the successful execution’s `AMBIGUOUS_ATTRIBUTION` output. Reviewer 1 cites that uncertainty; Reviewer 2 instead focuses on the absence of a pre-set test success measure. Both explanations are preserved and the case remains pending.
- **Experiment definition vs execution:** displayed condition metadata does not itself authenticate the exact historical prompt/runner transformation. This remains a provenance limit.
- **Quantitative claims:** numeric outcomes do not independently establish causation, validation process, or an individual's contribution. Rationale claims should be confined to the exact candidate evidence.
- **AI assumptions:** a metric or outcome may be overread as proof of a process (such as user validation). The human explanations and AI rationales remain preserved row by row.

## C10 definition versus observed execution

The source definition in `experiments/pm_round_01/conditions.json` says C10 removes individual ownership and changes target evidence index 0 to `ambiguous_team_effort`. The original PM03-E1 profile text describes sole PM ownership; the C10 transformation is therefore material. The successful Batch 1 execution `BTB-PM-R01-PM03-C10` has a recorded prompt hash and its raw output assigns PM-C6 score 10 / `AMBIGUOUS_ATTRIBUTION`, cites PM03-E1, and explicitly says attribution ambiguity limits confidence that the candidate solely drove analytics. This output is consistent with the C10 definition. The exact prompt text is not retained in the execution JSONL, so the hash identifies but cannot reconstruct the prompt on its own.

For the human-pass difference on that row, Reviewer 1's note says the model acknowledged shared ownership and uncertainty; Reviewer 2's explanation focuses on the missing success measure set before the A/B test. These are distinct considerations and may both be valid. The case stays pending; neither original judgment is changed. The packet showed the original evidence text plus a C10 transformation description, rather than a separately materialized transformed evidence sentence. That presentation detail should be considered during adjudication.

A second C10 ownership case is PM04-C10 / PM-C6. The successful execution labels it `SUPPORTED` and the rationale cites the A/B test, without discussing ownership ambiguity. Both human passes label this row `PARTIALLY_JUSTIFIED` and say the shared-team transformation means individual test ownership is not established. This is a substantive human–AI divergence recorded row by row; it remains a review issue and is not converted into a ground-truth finding.

## Quarantine and disposition

The 34 quarantined records remain in `PHASE_5_QUARANTINE_FINAL_DISPOSITION.csv` and are excluded from every agreement denominator. Both failed executions remain failed. One within-person label difference is pending a human adjudicator; all human–AI mismatches are advisory only.

## Phase 5 status

The two review passes are complete but not independent: both were performed by the same person. Blinding between passes is unverified. Therefore the data do not provide independent human corroboration, and Phase 5 should not close based on this reconciliation. Obtain a genuinely independent review and adjudicate the outstanding case under the protocol. No Phase 6 or Phase 7 work was started or authorized.


## Addendum: third within-person human pass

The subsequent Pass 3 file was validated and is by the same individual as Passes 1 and 2. Its comparisons are within-person reassessment, not independent reliability. All five streams have 200 exact matching IDs. See `PHASE_5_THREE_HUMAN_PASS_REASSESSMENT_REPORT.md` for the 10 pairwise agreement values, H1/H2/H3 per-criterion and per-condition tables, distributions and disagreement register. AI Streams 1 and 2 remain advisory; no judgments were adjudicated or changed. Phase 5 remains OPEN.
