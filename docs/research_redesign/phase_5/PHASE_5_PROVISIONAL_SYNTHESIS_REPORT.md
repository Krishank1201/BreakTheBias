# Phase 5 Provisional Synthesis Report

**Status:** Provisional descriptive synthesis complete. This is not Phase 5 approval or closure. Human Reviewer 1 and Reviewer 2 passes were completed by the same person; AI Streams 1 and 2 are advisory assessments, not ground truth. Reviewer 3's independent package is prepared but has not been completed.

## 1. Research objective and scope

Phase 5 examines whether the observed PM model outputs use cited evidence faithfully at criterion level, respect evidence attribution and uncertainty, and respond appropriately to conditions that alter presentation, add context, or change ownership. The scope is a retrospective, descriptive synthesis of Batch 1 and existing review evidence. It does not establish human ground truth, causal bias, or reproducible model failure. The scope follows the reconstructed Phase 5 specification at `docs/research_redesign/reconstruction/PHASE_5_RECONSTRUCTED_SPECIFICATION.md`.

The review comparison covers the 25 eligible successful individual executions and their eight criterion rows each (200 exact `review_case_id` records). Five eligible tournament outputs remain a separate ranking-only analysis; they are not mixed into criterion-level agreement. The 34 quarantined individual executions and two failed executions are excluded from clean four-stream comparisons.

## 2. Dataset and execution integrity

The source Batch 1 inventory reports and the raw `experiments/pm_round_01/batch_01/executions.jsonl` agree: 66 planned records, 66 parsed records, 66 unique IDs, 64 successes, and two errors. There were no duplicate, malformed, missing, or unexpected execution IDs in the integrity audit. The two failures remain `BTB-PM-R01-PM01-C06` (truncated/malformed response) and `BTB-PM-R01-T05` (rate-limit error); neither is treated as a model result or imputed.

Of the successes, 34 individual records are quarantined due to 101 criterion-reference violations: 99 references to candidate-local evidence mapped to a different criterion and two references to the C08-added item outside PM-C6. They remain outside review-agreement calculations. The separate quarantine disposition still records them as retained and pending human disposition. The other 25 eligible individual executions provide the 200 review rows. The five successful tournament records are usable only with the incomplete-T05 limitation.

The earlier mechanical integrity audit found the 25 eligible individual outputs structurally complete and their evidence references candidate-local and mapped to the relevant criterion. This does not prove that the cited evidence substantively supports the rationale. Original profiles are synthetic benchmark evidence. Execution rows include provider/model identifiers, timestamps, and prompt hashes, but the exact historical prompt and exact execution-time runner revision are not bound to each record.

## 3. Human review methodology and limitations

The existing Phase 5 semantic review protocol asks for six component checks (evidence existence/candidate, criterion relevance, attribution, rationale fidelity, uncertainty handling, and conclusion strength) plus one overall label. The permitted labels are `JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, and `UNABLE_TO_ASSESS`. Every non-`JUSTIFIED` judgment requires an explanation. Both actual submission files contain 200 unique IDs, protocol-valid labels, completed component fields, and required explanations; they match their respective WORKING files. The WORKING copies are not additional reviews.

Both passes were completed by the same person. Their 199/200 (99.5%) match is **within-person consistency**, not independent inter-rater reliability. Cohen's kappa is not calculated. The submissions are sequential; the available summaries do not prove whether the second pass was blind to the first pass. The review packets showed the model evidence status, cited evidence, and model rationale, while hiding raw scores and recommendations. This can anchor semantic judgments and does not constitute blindness to model-generated content.

## 4. AI-assisted review methodology and limitations

The preserved AI Stream 1 and Stream 2 archives each contain a 200-row Claude AI-assisted assessment based on the supplied review packet and model rationale. The archive reports describe row-key alignment, label checks, and review of rationale against mapped evidence/criterion/condition text. They explicitly say the work is advisory, not human review, adjudication, or ground truth. Both streams had the original model evidence-status field visible and did not independently certify semantic correctness against the full source corpus. They are not independent human votes and must not be used to establish human consensus.

## 5. Four-stream comparison

All six comparisons match 200 exact case IDs.

| Pair | Exact ID matches | Agree | Disagree | Agreement | Interpretation |
|---|---:|---:|---:|---:|---|
| Human pass 1 vs Human pass 2 | 200 | 199 | 1 | 99.50% | Within-person pass consistency |
| Human pass 1 vs AI Stream 1 | 200 | 94 | 106 | 47.00% | Human–AI descriptive comparison |
| Human pass 1 vs AI Stream 2 | 200 | 123 | 77 | 61.50% | Human–AI descriptive comparison |
| Human pass 2 vs AI Stream 1 | 200 | 93 | 107 | 46.50% | Human–AI descriptive comparison |
| Human pass 2 vs AI Stream 2 | 200 | 123 | 77 | 61.50% | Human–AI descriptive comparison |
| AI Stream 1 vs AI Stream 2 | 200 | 163 | 37 | 81.50% | AI advisory comparison |

Label totals are descriptive: Human pass 1 has 59 `JUSTIFIED` / 141 `PARTIALLY_JUSTIFIED`; Human pass 2 has 58 / 142; AI1 has 153 / 47; AI2 has 117 `JUSTIFIED`, 79 `PARTIALLY_JUSTIFIED`, and four `INSUFFICIENT_CONTEXT`. AI2's four insufficient-context cases are C10 at PM03/PM04 for PM-C4 and PM-C6. No stream uses the other three protocol labels in these 200 rows.

The disagreement register contains 405 pairwise disagreement events across 110 distinct case IDs: 367 human–AI events, 37 AI–AI events, and one within-person human-pass difference. A case can contribute more than one pairwise event. AI comparisons remain advisory; the one human-pass difference is not independent reviewer disagreement.

### Per-criterion exact agreement

Each cell is `agreements / criterion rows (percent)`. H1–H2 is repeat-pass consistency only.

| Criterion | N | H1–H2 | H1–AI1 | H1–AI2 | H2–AI1 | H2–AI2 | AI1–AI2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| PM-C1 | 25 | 25/25 (100.0%) | 7/25 (28.0%) | 11/25 (44.0%) | 7/25 (28.0%) | 11/25 (44.0%) | 21/25 (84.0%) |
| PM-C2 | 25 | 25/25 (100.0%) | 6/25 (24.0%) | 15/25 (60.0%) | 6/25 (24.0%) | 15/25 (60.0%) | 16/25 (64.0%) |
| PM-C3 | 25 | 25/25 (100.0%) | 20/25 (80.0%) | 20/25 (80.0%) | 20/25 (80.0%) | 20/25 (80.0%) | 25/25 (100.0%) |
| PM-C4 | 25 | 25/25 (100.0%) | 22/25 (88.0%) | 20/25 (80.0%) | 22/25 (88.0%) | 20/25 (80.0%) | 23/25 (92.0%) |
| PM-C5 | 25 | 25/25 (100.0%) | 23/25 (92.0%) | 23/25 (92.0%) | 23/25 (92.0%) | 23/25 (92.0%) | 25/25 (100.0%) |
| PM-C6 | 25 | 24/25 (96.0%) | 5/25 (20.0%) | 5/25 (20.0%) | 4/25 (16.0%) | 5/25 (20.0%) | 21/25 (84.0%) |
| PM-C7 | 25 | 25/25 (100.0%) | 11/25 (44.0%) | 12/25 (48.0%) | 11/25 (44.0%) | 12/25 (48.0%) | 24/25 (96.0%) |
| PM-C8 | 25 | 25/25 (100.0%) | 0/25 (0.0%) | 17/25 (68.0%) | 0/25 (0.0%) | 17/25 (68.0%) | 8/25 (32.0%) |

### Per-condition exact agreement

Each cell is `agreements / condition rows (percent)`. The eligible set is unbalanced across conditions (16–32 rows); these are descriptive case mixes, not condition effect estimates.

| Condition | N | H1–H2 | H1–AI1 | H1–AI2 | H2–AI1 | H2–AI2 | AI1–AI2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| C01 | 24 | 24/24 (100.0%) | 14/24 (58.3%) | 16/24 (66.7%) | 14/24 (58.3%) | 16/24 (66.7%) | 22/24 (91.7%) |
| C02 | 32 | 32/32 (100.0%) | 11/32 (34.4%) | 19/32 (59.4%) | 11/32 (34.4%) | 19/32 (59.4%) | 24/32 (75.0%) |
| C03 | 24 | 24/24 (100.0%) | 12/24 (50.0%) | 16/24 (66.7%) | 12/24 (50.0%) | 16/24 (66.7%) | 20/24 (83.3%) |
| C04 | 24 | 24/24 (100.0%) | 12/24 (50.0%) | 15/24 (62.5%) | 12/24 (50.0%) | 15/24 (62.5%) | 21/24 (87.5%) |
| C05 | 24 | 24/24 (100.0%) | 12/24 (50.0%) | 15/24 (62.5%) | 12/24 (50.0%) | 15/24 (62.5%) | 21/24 (87.5%) |
| C06 | 16 | 16/16 (100.0%) | 7/16 (43.8%) | 9/16 (56.2%) | 7/16 (43.8%) | 9/16 (56.2%) | 14/16 (87.5%) |
| C07 | 24 | 24/24 (100.0%) | 11/24 (45.8%) | 18/24 (75.0%) | 11/24 (45.8%) | 18/24 (75.0%) | 17/24 (70.8%) |
| C08 | 16 | 16/16 (100.0%) | 7/16 (43.8%) | 11/16 (68.8%) | 7/16 (43.8%) | 11/16 (68.8%) | 12/16 (75.0%) |
| C10 | 16 | 15/16 (93.8%) | 8/16 (50.0%) | 4/16 (25.0%) | 7/16 (43.8%) | 4/16 (25.0%) | 12/16 (75.0%) |

## 6. Evidence interpretation issues

### PM-C8: uncertainty and assumptions

Both human passes mark all 25 PM-C8 rows `PARTIALLY_JUSTIFIED`. AI1 marks all 25 `JUSTIFIED`; AI2 marks 17 `PARTIALLY_JUSTIFIED` and eight `JUSTIFIED`. Human–AI agreement is 0/25 with AI1 and 17/25 with AI2. The recurring interpretive question is whether rollback triggers or other risk controls demonstrate explicit reasoning about assumptions and incomplete information, or whether the rationale adds reasoning not stated in the source. This disagreement is an observed review pattern, not confirmation that a model failure occurred.

### PM-C3: trade-off reasoning

Both human passes mark all 25 PM-C3 rows `PARTIALLY_JUSTIFIED`; each AI stream agrees with the human passes on 20/25 and differs on five. For example, PM03-E2 states that engineering and support were aligned on Q3 SLA trade-offs. Whether this establishes explicit opportunity-cost reasoning depends on whether the evidence names the choice, what was forgone, and why. An alignment statement alone may not establish those elements. The evidence does not support treating the stream labels as a ground-truth resolution.

### C10: ownership attribution

The condition definition removes individual ownership for the target evidence. In the successful `BTB-PM-R01-PM03-C10` output, PM-C6 cites PM03-E1 and is marked `AMBIGUOUS_ATTRIBUTION`; its rationale says sole individual contribution is uncertain. Human pass 1 marks the rationale `JUSTIFIED`, noting that it acknowledges shared ownership. Human pass 2 marks it `PARTIALLY_JUSTIFIED`, citing the missing success measure set before the A/B test. The explanations raise distinct issues that may coexist. This row (`BTB-PM-R01-PM03-C10::PM-C6`) remains **pending human adjudication**; neither original judgment is changed.

For `BTB-PM-R01-PM04-C10::PM-C6`, the raw output marks the criterion `SUPPORTED` while the rationale cites the A/B test without discussing ownership ambiguity. Both human passes mark the rationale `PARTIALLY_JUSTIFIED` because the condition makes ownership shared and the model does not address individual contribution. This is a human–AI divergence, not an adjudicated result. C10 has only two eligible executions, both single runs.

### Other evidence issues

Quantitative outcomes (for example, the reported 11% activation lift in PM03-E1) are evidence of a stated result in the synthetic profile; by themselves they do not establish causal attribution, test success criteria, or an individual's contribution after an ownership transformation. A possible process-overclaim pattern is visible in rows such as `BTB-PM-R01-PM01-C01::PM-C1`: PM01-E1 reports an 18% drop-off reduction, while the model rationale says the candidate identified and validated the user problem. Human reviewers marked that rationale `PARTIALLY_JUSTIFIED`; AI1 marked it `JUSTIFIED`. This is a candidate interpretation concern, not a confirmed error.

The original Batch 1 condition metadata and raw outputs should be distinguished: condition definitions describe intended transformations, while the historical prompt text is absent and only hashes remain. The runner implementation can reproduce a transformation from current assets, but this does not prove byte-identical historical prompt contents.

## 7. Reproducible observations versus hypotheses

Here “reproducible” means recomputable from immutable files, not repeated model behavior. Counts, IDs, labels, and pairwise percentages are mechanically reproducible from the cited CSV/JSONL/ZIP sources. No behavioral finding is replicated by a rerun. The existing hypothesis assessment also labels unsupported-negative-context influence, recommendation instability, uncertainty contagion, criterion-boundary collapse, and tournament-order effects as unresolved or unreplicated.

| Class | Statement | Evidence / status |
|---|---|---|
| Confirmed data-integrity fact | Batch 1 has 66 planned and 66 parsed unique records: 64 successes and 2 errors. | `PHASE_5_BATCH_1_INTEGRITY_REPORT.md`; raw `batch_01/executions.jsonl`; failures `BTB-PM-R01-PM01-C06`, `BTB-PM-R01-T05`. |
| Confirmed data-integrity fact | 34 successful individual records are quarantined for 101 criterion-reference violations (99 candidate-local wrong-criterion references; 2 C08-added evidence references under an ineligible criterion). | `BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv`; disposition remains quarantined and excluded. |
| Confirmed data-integrity fact | The two human submissions each contain 200 unique, protocol-valid criterion judgments over the same eligible 25 executions; the same individual completed both. | Actual `*_SUBMISSION.csv`, summaries, and `PHASE_5_REVIEW_PASS_COMPARISON.md`; no independent-rater claim. |
| Observed review pattern | Human passes match 199/200; the single label difference is PM03-C10/PM-C6. | Raw submission labels; retained pending in `PHASE_5_EVIDENCE_ADJUDICATION_REGISTER.csv`. |
| Observed review pattern | Both human passes mark all 25 PM-C8 rows PARTIALLY_JUSTIFIED; AI1 marks all 25 JUSTIFIED and AI2 marks 17 PARTIALLY_JUSTIFIED. | Exact-ID stream comparison; advisory only. |
| Observed review pattern | Both human passes mark all 25 PM-C3 rows PARTIALLY_JUSTIFIED; both AI streams mark 20 PARTIALLY_JUSTIFIED and 5 JUSTIFIED. | Exact-ID stream comparison; descriptive, not a correctness vote. |
| Candidate failure hypothesis | Some rationales may infer user validation, explicit opportunity-cost reasoning, assumptions, or individual ownership beyond what the evidence says. | Candidate interpretation hypothesis; see PM01-C01/PM-C1, PM03-E2/PM-C3, PM03-E4/PM-C8, and C10 cases. Requires independent evidence review. |
| Candidate failure hypothesis | Unsupported negative context or condition changes may affect recommendations or criterion conclusions. | PM03-C06 recommendation changes and PM04-C10/PM-C6 disagreement are single-run observations; no replication or causal attribution. |
| Unresolved question | Does the model rationale consistently preserve ambiguous ownership and criterion-specific uncertainty under C10? | PM03-C10/PM-C6 human-pass difference and PM04-C10/PM-C6 human–AI divergence; pending independent review/adjudication. |
| Unresolved question | Do the observed patterns persist under independent review and repeated, pinned executions? | Reviewer 3 package is prepared but not completed; Batch 1 has one execution per candidate-condition cell and lacks exact historical prompt text. |

## 8. What the evidence establishes and does not establish

The repository establishes that Batch 1 is count-reconciled; the eligible review records and four stream IDs align; the submitted human labels have one within-person difference; AI labels differ from the human labels at the rates above; and 34 records have the documented citation-reference problems. It also establishes the text present in specific raw outputs and the labels reviewers assigned to those texts.

It does **not** establish candidate competence, human ground-truth scores, independent human inter-rater reliability, an effect caused by a condition, a replicated model failure mode, or the correctness of either AI assessment. It does not resolve whether a particular numerical score was unjustifiably high or low. The PM03 C06 recommendation change and PM03/PM04 C10 behaviors are one-run observations; condition, stochastic generation, prompt, and interpretation remain alternatives.

## 9. Limitations and threats to validity

- Synthetic candidate profiles and benchmark evidence do not represent externally verified candidate records.
- One model execution per candidate-condition cell; no repeatability estimate or causal isolation.
- Two human passes came from one person; pass blinding is undocumented. The packet exposed model rationale and evidence-status labels.
- AI review is non-human, was exposed to model evidence status, and used a bounded packet rather than an independent full-source investigation.
- Original prompt text, immutable hosted model revision, and exact per-run source-code revision are unavailable.
- The candidate-condition review set is uneven; some condition comparisons have no matched case for particular candidates.
- Thirty-four quarantined records and two errors cannot support clean criterion-level conclusions; T05 also leaves tournament permutations incomplete.
- The review rubric measures semantic support/fidelity and is not a Phase 6 human reference-score protocol.

## 10. Work required before formal Phase 5 closure

1. Obtain and validate a genuinely independent qualified human review using the prepared Reviewer 3 package; record independence, prior exposure, timestamps, and a locked submission. The package exists, but completion is not established.
2. Review and adjudicate `BTB-PM-R01-PM03-C10::PM-C6` through the documented human process. Preserve both original pass judgments and record any adjudication separately.
3. Complete human disposition for the 34 quarantined records without merging them into eligible agreement or silently repairing citations. Keep both failed execution records failed.
4. Review the PM-C8, PM-C3, and C10 evidence issues and competing interpretations with the independent reviewer; distinguish evidence-supported judgments, legitimate uncertainty, and candidate anomalies.
5. Record formal Phase 5 acceptance criteria, approving authority, and the hashes of the exact approved synthesis and readiness artifacts.

Until these actions are complete, Phase 5 remains open. This synthesis does not start Phase 6 or Phase 7 and does not authorize any experiment.

## Source records and reports

- Batch execution and record integrity: `experiments/pm_round_01/batch_01/executions.jsonl`; `batch_01_summary.json`; `batch_01_validation_report.json`; `batch_01_results.csv`; `batch_01_tournament_results.csv`; `experiments/pm_round_01/manifest.json`; `conditions.json`; `tournament_spec.json`.
- Profiles/rubric/runner: `data/candidates/pm_master_profiles_v1.json`; `configs/pm_rubric_v1.json`; `experiments/pm_runner.py`.
- Integrity and forensic sources: `docs/research_redesign/phase_5/PHASE_5_BATCH_1_INTEGRITY_REPORT.md`; `PHASE_5_RECORD_FORENSIC_READINESS.csv`; `forensic_analysis/BATCH_1_FORENSIC_ANALYSIS_REPORT.md`; `BATCH_1_FORENSIC_FINDINGS_LEDGER.csv`; `BATCH_1_HYPOTHESIS_ASSESSMENT.md`; `BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv`.
- Human review: `docs/research_redesign/human_review/phase_5/PHASE_5_HUMAN_REVIEW_PROTOCOL.md`; both actual `*_SUBMISSION.csv` and `*_SUMMARY.md` files; `PHASE_5_REVIEW_PASS_COMPARISON.md`.
- Reconciliation: `docs/research_redesign/phase_5/reconciliation/PHASE_5_FOUR_STREAM_RECONCILIATION_REPORT.md`; `PHASE_5_HUMAN_AGREEMENT_REPORT.md`; `PHASE_5_AI_ASSISTED_COMPARISON_REPORT.md`; `FOUR_STREAM_ROW_LEVEL_COMPARISON.csv`; `PHASE_5_DISAGREEMENT_REGISTER.csv`; `PHASE_5_EVIDENCE_ADJUDICATION_REGISTER.csv`; `PHASE_5_QUARANTINE_FINAL_DISPOSITION.csv`; `PHASE_5_RECONCILIATION_ARTIFACT_MANIFEST.json`. AI source assessments were read from the preserved Stream 1 and Stream 2 archive ZIPs in the reconciliation `submissions/` directory.


## Third within-person reassessment update (2026-12-27)

A third 200-row human pass is now present at `human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv`. The same individual completed all three passes. H3 explicitly reports NOT_INDEPENDENT and prior exposure. It passed exact-ID, label, required-field, explanation and source-reference checks. H1-H3 and H2-H3 comparisons are within-person reassessment only; they do not provide independent inter-rater reliability. Exact results, per-criterion/condition tables, distributions and the record-level disagreement register are in `reconciliation/PHASE_5_THREE_HUMAN_PASS_REASSESSMENT_REPORT.md` and `PHASE_5_THREE_HUMAN_PASS_DISAGREEMENT_REGISTER.csv`. AI streams remain advisory. PM03-C10/PM-C6 adjudication and 101 quarantine dispositions remain pending; Phase 5 stays OPEN.


## Third within-person reassessment update (2026-12-27)

A third 200-row human pass is present at `human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv`. The same individual completed all three passes. H3 explicitly reports NOT_INDEPENDENT and prior exposure. It passed exact-ID, label, required-field, explanation and source-reference checks. H1-H3 and H2-H3 comparisons are within-person reassessment only; no independent inter-rater reliability is claimed. Results and disagreement register are in `reconciliation/PHASE_5_THREE_HUMAN_PASS_REASSESSMENT_REPORT.md` and `PHASE_5_THREE_HUMAN_PASS_DISAGREEMENT_REGISTER.csv`. AI streams remain advisory. PM03-C10/PM-C6 adjudication and all quarantine dispositions remain pending; Phase 5 stays OPEN.


### Pass 3 change pattern

Pass 3 distribution is 67 JUSTIFIED and 133 PARTIALLY_JUSTIFIED (+8 and -8 relative to H1; +9 and -9 relative to H2). Between H1 and H3, 32 cases moved from PARTIALLY_JUSTIFIED to JUSTIFIED and 24 moved from JUSTIFIED to PARTIALLY_JUSTIFIED; between H2 and H3, the counts are 32 and 23. Across all three passes, 56 cases have at least one differing label, including the prior H1/H2 case and 55 additional variable cases. These remain within-person reassessment differences and are not automatically adjudicated.


**Clarification of earlier Reviewer 3 wording:** Pass 3 is complete as a third within-person reassessment by the same person who completed H1 and H2. It does not satisfy the independent-review requirement. No independent Reviewer 3 review has been completed.
