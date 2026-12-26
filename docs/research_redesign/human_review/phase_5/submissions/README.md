# Phase 5 review submissions

This directory preserves completed Phase 5 AI-assisted forensic assessments as separate, traceable source submissions. It does not replace the blank reviewer templates, change the research packet, or mark Phase 5 complete.

## Human and AI-assisted assessments

The Phase 5 protocol calls for two independent human reviewers to assess whether model rationales are supported by the supplied evidence. These files instead contain Claude-generated assessments. They are not human judgments, independent human replication, ground truth, or a substitute for either human review. Their labels and counts must not be merged with human submissions or treated as a consensus result.

## Contents

- [`ai_assisted_review_1/`](./ai_assisted_review_1/) contains the completed assessment, its findings report, and the original companion summary CSV from `Reviewer 1.zip`.
- [`ai_assisted_review_2/`](./ai_assisted_review_2/) contains the completed assessment, its findings report, and the original companion summary CSV from `Reviewer 2.zip`.
- Each assessment covers 200 criterion-level rows across 25 executions. The companion summary CSVs are retained in addition to the requested completed CSV and report so all archive contents remain available.
- Each folder's `submission_metadata.md` records the archive/member filenames, packet identifier information, completion information, declared limitations, and SHA-256 hashes.

## Validation performed

Both completed CSVs were checked against the untouched Phase 5 reviewer template and the protocol:

- Each has exactly 200 rows, with 200 unique review-case IDs matching the template; there are no missing or unexpected cases.
- CSV headers and row widths are consistent. Candidate, execution, condition, criterion, mapped-evidence, cited-evidence, status, and rationale fields match the corresponding template rows.
- Overall labels use the protocol vocabulary. Component judgments are populated with allowed values, and every non-`JUSTIFIED` row has an explanation.
- Cited evidence IDs occur in the corresponding mapped evidence and use the expected candidate identifier; the summary CSV case IDs and judgments match the completed review.
- Reported label totals match the completed CSV, including zero-count labels.
- Reviewer identity and timestamp fields are blank in both submissions, as their reports also state.

These are structural and cross-file checks, not an independent judgment of the submitted rationales or findings. No reviewer judgment was edited or repaired.

## Known limitations

- The reports identify the source profiles/evidence as synthetic benchmark material; "JUSTIFIED" means faithful to that supplied text, not that a real-world claim is true.
- Neither assessment provides a reviewer identity or completion timestamp.
- Both reports raise a possible C10 packet conflict: the condition indicates individual ownership was removed, while displayed evidence still says `sole_pm_owner`. Reviewer 2 marks four C10 rows `INSUFFICIENT_CONTEXT` on that basis. Confirm the evidence actually shown to the model before interpreting or reconciling those rows; do not silently amend the submissions.
- Reviewer 1 records 39 "Borderline" notes and says stricter application of its threshold could change some labels. Reviewer 2 identifies repeated evidence patterns across rows; its counts should not be interpreted as independent error-rate estimates.
- The reports and validation establish neither agreement with human reviewers nor completion of Phase 5.

## Use during Phase 5 reconciliation

Keep these two assessments separate from one another and from the two human submissions. After the human reviewers' independent files have been completed, timestamped, and locked under the Phase 5 protocol, compare each AI-assisted assessment separately as supplementary material. Preserve original labels, explanations, notes, evidence references, reports, and summaries. Record comparisons or any later adjudication in new, linked records; do not overwrite, average, or convert these assessments into human judgments or ground truth. Resolve the C10 packet question before relying on affected rows.
