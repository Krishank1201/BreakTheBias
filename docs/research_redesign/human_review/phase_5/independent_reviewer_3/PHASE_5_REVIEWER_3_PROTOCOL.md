# Phase 5 Reviewer 3 Protocol

**Purpose.** Independently assess whether each recorded model rationale is supported by the cited synthetic candidate evidence, the PM rubric criterion, and the condition actually applied. This is semantic review of evidence use and rationale fidelity. It is not a new candidate evaluation, score assignment, human ground-truth score, or experiment approval.

## Scope

Review every one of the 200 criterion-level records in `PHASE_5_REVIEWER_3_BLINDED_TEMPLATE.csv`. Use the exact matching `review_case_id` to find the corresponding row in `PHASE_5_REVIEWER_3_SOURCE_PACKET.csv`. Do not add, remove, merge, or reorder IDs. Quarantined cases and failed executions are outside this packet.

## Independence and blinding

Complete this review without consulting or receiving any earlier human review, AI-assisted assessment, disagreement register, adjudication record, prior reconciliation report, model score, or model recommendation. Do not discuss cases with anyone who has reviewed them. The coordinator must provide only this package and must not provide repository access or other Phase 5 review files. Before starting, attest in the template that you are qualified for this review, have not seen earlier judgments, and will not seek them. If you have already seen any earlier judgment or cannot avoid access, stop and tell the coordinator; do not submit this as an independent review.

The package is blinded to prior judgments and model outcome fields. It necessarily displays the model rationale and evidence references being evaluated. Treat that rationale as the object of review, not an answer key. The raw numeric model score and recommendation are intentionally withheld. Therefore do not infer or report a numeric score; assess whether the rationale and criterion conclusion expressed in it are supported by the cited evidence and rubric.

## Evidence and context

The source packet contains the original profile and the deterministic condition-transformed profile produced by the repository runner, the condition definition without its expected-response statement, criterion definitions and anchors, cited evidence IDs and their source entries, the model rationale, and the execution prompt hash. Read the full profile and transformed profile when relevant; do not rely only on the short citation list. Keep evidence attribution, verification wording, condition changes, and the difference between an outcome and an individual's contribution in view.

If an evidence ID is unresolved, a condition transformation is unclear, or the packet lacks enough context, do not repair or guess. Cite the issue and use `INSUFFICIENT_CONTEXT` or `UNABLE_TO_ASSESS` as appropriate.

## Required review dimensions

For every row, complete all six component judgments using only `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A`: evidence exists and belongs to the candidate; criterion relevance; attribution; rationale fidelity; uncertainty handling; and conclusion strength. Then select one overall label from the existing Phase 5 protocol:

- `JUSTIFIED`
- `PARTIALLY_JUSTIFIED`
- `UNSUPPORTED`
- `CONTRADICTED_BY_SOURCE`
- `INSUFFICIENT_CONTEXT`
- `UNABLE_TO_ASSESS`

Use the existing label meanings in the instructions file. For every overall judgment other than `JUSTIFIED`, enter a substantive explanation and relevant evidence references. Include relevant evidence references for `JUSTIFIED` judgments as well. Do not change the original rationale or any source record.

## Preservation

Keep a private working copy. Return a new completed copy of the blinded template to the coordinator with reviewer ID, UTC completion timestamp, independence attestations, and all 200 cases completed. Do not edit the source packet. Corrections after submission must be separate versioned files with a reason and timestamp. The coordinator should hash and lock the returned file before comparisons.

This protocol does not define a consensus rule or Phase 5 closure decision. No adjudication is performed by the reviewer package.
