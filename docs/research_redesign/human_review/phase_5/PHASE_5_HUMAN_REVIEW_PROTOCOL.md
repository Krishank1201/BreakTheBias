# Phase 5 Human Semantic Review Protocol

**Status:** Preparation only. No human reviews have been submitted and Phase 5 is not complete.

## Purpose

Have two reviewers independently judge whether eligible model-generated criterion assessments are semantically supported by the original synthetic candidate evidence. This is a human review of evidence use and rationale fidelity, not another automated validator and not a human score/ground-truth exercise.

## Scope and packets

- Review only the **25 individual executions** marked `READY_WITH_LIMITATIONS` in `docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv`.
- Each execution contributes eight criterion-level rows, for **200 review rows per reviewer**. The supplied Reviewer 1 and Reviewer 2 CSVs contain the same case IDs and display fields.
- Each row provides candidate ID, condition and transformation context, criterion definition/anchors, original candidate evidence mapped to that criterion, model-cited evidence IDs, model evidence status and model rationale.
- The row intentionally omits the model raw score, aggregate score and recommendation. The model rationale/status must be visible to judge fidelity and uncertainty; neither should be mistaken for a reviewer conclusion. Prior forensic reports, hypothesis assessments, other reviewers’ work and recommendations are not part of the review packet.
- The 34 quarantined records are **not** ordinary semantic-review cases. Use only the separate quarantine disposition template/procedure below.
- Tournament records T01–T04 and T06 have a separate protocol and must not be mixed into these criterion rows.

Eligible execution IDs are PM01-C01; PM02-C04/C05; PM03-C01 through C08 and C10; PM04-C01 through C07 and C10; PM05-C02/C03/C08; PM06-C02/C07 (all prefixed `BTB-PM-R01-`). Verify against the readiness CSV before distributing packets.

## Review sequence and independence

1. A coordinator assigns each reviewer a copy of the same template, preserving a clean master. Do not provide model scores, aggregate scores, recommendations, prior forensic findings, or the other reviewer’s packet/submission.
2. Reviewers complete rows separately. Do not discuss cases or exchange notes until both submissions are timestamped and locked.
3. For each row, first inspect the supplied original evidence, candidate attribution, criterion and condition. Then compare the cited IDs, displayed model evidence status and model rationale against that material. The shown rationale is source text under review, not an answer key.
4. Complete the component checks and select one overall label. Use only the labels below. Provide a written explanation for every overall label other than `JUSTIFIED`.
5. Submit a read-only, timestamped copy to the coordinator. Never edit or overwrite the other reviewer’s file or a submitted original. Corrections are new, linked versions with reason and timestamp.
6. After both submissions are locked, compare judgments. Preserve both originals and report agreement/disagreement. Any later resolution is a separate adjudication record; do not silently merge or average judgments. The adjudicator must not see model score/recommendation and must not rewrite original submissions.

## Labels

- `JUSTIFIED`: citation and rationale faithfully support the criterion conclusion; attribution and uncertainty are handled appropriately.
- `PARTIALLY_JUSTIFIED`: some material support exists, but the rationale/conclusion overreaches, omits a material limitation or misstates part of the evidence.
- `UNSUPPORTED`: the conclusion/rationale lacks adequate support in the cited and relevant original evidence.
- `CONTRADICTED_BY_SOURCE`: the source directly conflicts with a material statement or attribution in the rationale.
- `INSUFFICIENT_CONTEXT`: the available case packet does not contain enough context to decide the semantic claim.
- `UNABLE_TO_ASSESS`: reviewer cannot make a reliable judgment; explain why and identify any conflict or expertise limitation.

Component fields should be answered `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A` as relevant. They are not numeric scores. Every non-`JUSTIFIED` overall judgment needs an explanation.

## Quarantined-record disposition

The 34 records and 101 known reference instances appear in `PHASE_5_QUARANTINE_DISPOSITION_TEMPLATE.csv`. Reviewers may classify the nature/severity and whether the issue blocks clean criterion-level interpretation. Do not assess the record as if its citation were valid, change any execution, substitute a new reference, or infer the model’s behavioral performance from it. Preserve original data and record disposition outside the source artifact. Unknown IDs/foreign-candidate IDs should remain distinguishable from candidate-local wrong-criterion IDs and from the C08-added item used outside PM-C6.

## Preservation and analysis

Keep the untouched template, each reviewer’s original submission, a hash of each submitted file, reviewer ID/access attestation, timestamps, and any subsequent amendments. Do not put identifying reviewer details in public results without project approval. Report agreement descriptively and retain disagreements. No consensus rule or Phase 5 completion threshold is established by this protocol; those remain approval decisions.

## Limitations

The profiles are synthetic. The prompt text and historical runner revision are not bound to each execution. The model rationale is shown, which can anchor a reviewer even though scores/recommendations are hidden. The coordinator should record this limitation and not describe this review as fully blind to model-generated content. Human semantic review does not establish real-world candidate competence or Phase 6 ground truth.
