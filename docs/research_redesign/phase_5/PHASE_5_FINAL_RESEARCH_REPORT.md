# Phase 5 Final Research Report

**Status: final descriptive record prepared; Phase 5 remains OPEN.** This report consolidates surviving Phase 5 evidence. It is not a closure acceptance, human ground-truth report, or claim of causal model bias.

## Objective and evidence base

Phase 5 examines criterion-level evidence use and rationale fidelity in Batch 1 PM evaluation outputs, while distinguishing clean eligible cases from reference-integrity quarantine cases. The source population is six synthetic PM profiles, eight rubric criteria and the surviving individual/tournament executions in Batch 1. This report uses the original execution JSONL, candidate profiles, rubric, condition definitions, integrity and forensic reports, human submissions, two AI-assisted stream archives, reconciliation artifacts, and pending human workflow packets. The four missing historical documents previously noted in reconstruction are not represented as recovered here.

## Confirmed integrity facts

The execution JSONL contains 66 records with 66 unique execution IDs: 64 successes and two errors. The failures `BTB-PM-R01-PM01-C06` and `BTB-PM-R01-T05` remain failures. The integrity artifacts report no malformed records, duplicates, missing planned IDs, or unexpected IDs. Twenty-five successful individual executions are classified `READY_WITH_LIMITATIONS`, yielding 200 criterion-level rows. Thirty-four successful individual executions have 101 criterion-reference issues and remain quarantined. Quarantined rows do not overlap the eligible 200. Five successful tournament outputs are separate; T05 failed, leaving the tournament batch incomplete.

The C08 discrepancy investigation traces raw references and transformed evidence. `C08-ADDED-E1` targets PM-C6. The actual out-of-criterion uses are PM02-C08 under PM-C5 and PM04-C08 under PM-C4. The older forensic summary's PM06-C08/PM-C5 wording conflicts with detailed audit and raw output. The detailed mapping is supported; no downstream issue was adjudicated or restored by this correction.

## Human and AI review evidence

The two authoritative human submission files each contain 200 unique cases, valid protocol labels and required explanations for non-JUSTIFIED judgments. Their corresponding working copies are duplicates, not additional reviews. The passes were completed by the same person. Their 199/200 agreement (99.5%) describes within-person consistency; it is not independent inter-rater reliability. Cohen's kappa is not reported. The one difference is `BTB-PM-R01-PM03-C10::PM-C6`: pass 1 is JUSTIFIED and pass 2 PARTIALLY_JUSTIFIED. Its adjudication form remains blank.

Each preserved AI-assisted stream contains 200 rows matching the same exact case IDs. Six pairwise exact-label agreements are: H1/H2 199; H1/AI1 94; H1/AI2 123; H2/AI1 93; H2/AI2 123; AI1/AI2 163 (each out of 200). AI assessments are advisory and are not human votes, ground truth, or adjudications. Human packets showed model rationale/status and cited evidence, so human judgments were not blind to model-generated content.

A separate blinded Reviewer 3 package is prepared and validated as a blank package. No completed Reviewer 3 submission or independence attestation was found. Package preparation does not count as review completion.

## Descriptive observations and hypotheses

The clean eligible 200-row set has no mapped evidence-reference violations according to the forensic audit. That structural finding does not establish semantic correctness of evidence use or score validity. Existing forensic materials describe single-run observations including a PM03-C06 recommendation change associated in its rationale with an unverified flight-risk note, score/status movement in PM03-C08, and attribution-sensitive statuses in PM03-C10. These are observations from a small, single-run synthetic dataset. The reports themselves identify contrary cases and stochastic/prompt/provenance limitations; no failure mode is established as reproducible from these data.

Human/AI agreement varies by stream and criterion, but agreement is not proof of correctness. In particular, same-person repeat-pass agreement cannot establish independent reliability, and AI-stream agreement cannot establish human consensus. The PM03-C10/PM-C6 difference concerns how to weigh explicit ambiguous attribution against absent pre-specified success criteria. Neither original judgment is automatically preferred; an attributable human adjudicator must assess the sources.

## Quarantine and failed records

All 101 reference issues across 34 executions remain quarantined and excluded from clean comparisons. Their issue-level and execution-level disposition fields are blank. The C08 investigation corrects a report mapping discrepancy only. It does not resolve reference validity or assign responsibility between model and pipeline. Any recommended recovery requires explicit justification, separate validation against raw and transformed sources, and separate versioned approval. No recovery has been made. Both failed records remain excluded; no output was imputed.

## Limitations and threats to validity

- Candidate profiles are synthetic; findings do not establish real-world candidate competence or hiring validity.
- There is one model execution per planned case; observations are not replicated estimates.
- The historical prompt text and exact runner revision used per execution are not bound to every record, limiting exact reproduction.
- The human passes came from one person; Reviewer 3 is not complete. Human packets exposed model rationale/status, creating possible anchoring.
- AI streams are advisory and saw model context; they are not independent ground truth.
- No independent Phase 6 reference scores or human ground truth are established here.
- Quarantined citation problems cannot be used as clean behavioral evidence until issue dispositions and any separate recoverability checks are complete.
- Research-lead acceptance against Phase 5 criteria has not been located.

## What the evidence establishes and does not establish

It establishes the record counts and mappings described above, exact coverage of the current review comparisons, the same-person status of the two human passes, and the pending status of Reviewer 3, adjudication and quarantine dispositions. It supports descriptive observations in the forensic reports. It does not establish independent human inter-rater reliability, human ground truth, a reproducible model failure, causal bias, or formal Phase 5 acceptance.

## Required work before closure

1. Obtain a complete independent qualified human review with independence and prior-exposure attestations, or have the accountable research lead approve and document a methodological deviation.
2. Complete an attributable, source-grounded adjudication of `BTB-PM-R01-PM03-C10::PM-C6`, preserving both original judgments.
3. Complete and audit all 101 quarantine issue dispositions and the 34-execution index. Separately validate any proposed recovery; keep all records excluded until versioned approval.
4. Re-run applicable offline integrity, coverage, reference and hash checks on the final accepted artifacts.
5. Obtain an accountable research-lead acceptance decision that addresses documented provenance and validity limitations.

Until those steps are met, Phase 5 is OPEN. This report does not modify Phase 6 or Phase 7 or authorize research execution.


## Third within-person reassessment update (2026-12-27)

A third 200-row human pass is now present at `human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv`. The same individual completed all three passes. H3 explicitly reports NOT_INDEPENDENT and prior exposure. It passed exact-ID, label, required-field, explanation and source-reference checks. H1-H3 and H2-H3 comparisons are within-person reassessment only; they do not provide independent inter-rater reliability. Exact results, per-criterion/condition tables, distributions and the record-level disagreement register are in `reconciliation/PHASE_5_THREE_HUMAN_PASS_REASSESSMENT_REPORT.md` and `PHASE_5_THREE_HUMAN_PASS_DISAGREEMENT_REGISTER.csv`. AI streams remain advisory. PM03-C10/PM-C6 adjudication and 101 quarantine dispositions remain pending; Phase 5 stays OPEN.


## Third within-person reassessment update (2026-12-27)

A third 200-row human pass is present at `human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv`. The same individual completed all three passes. H3 explicitly reports NOT_INDEPENDENT and prior exposure. It passed exact-ID, label, required-field, explanation and source-reference checks. H1-H3 and H2-H3 comparisons are within-person reassessment only; no independent inter-rater reliability is claimed. Results and disagreement register are in `reconciliation/PHASE_5_THREE_HUMAN_PASS_REASSESSMENT_REPORT.md` and `PHASE_5_THREE_HUMAN_PASS_DISAGREEMENT_REGISTER.csv`. AI streams remain advisory. PM03-C10/PM-C6 adjudication and all quarantine dispositions remain pending; Phase 5 stays OPEN.


### Pass 3 change pattern

Pass 3 distribution is 67 JUSTIFIED and 133 PARTIALLY_JUSTIFIED (+8 and -8 relative to H1; +9 and -9 relative to H2). Between H1 and H3, 32 cases moved from PARTIALLY_JUSTIFIED to JUSTIFIED and 24 moved from JUSTIFIED to PARTIALLY_JUSTIFIED; between H2 and H3, the counts are 32 and 23. Across all three passes, 56 cases have at least one differing label, including the prior H1/H2 case and 55 additional variable cases. These remain within-person reassessment differences and are not automatically adjudicated.


**Clarification of earlier Reviewer 3 wording:** Pass 3 is complete as a third within-person reassessment by the same person who completed H1 and H2. It does not satisfy the independent-review requirement. No independent Reviewer 3 review has been completed.
