# Reviewer 3 Instructions

1. Confirm you are a qualified reviewer and have not seen any earlier human or AI judgments, disagreement registers, adjudication records, or prior reconciliation reports. If either statement is false or uncertain, stop and contact the coordinator.
2. Work only from this independent reviewer package. Do not open the repository or request other Phase 5 files. Do not communicate about cases before your submission is locked.
3. Keep `PHASE_5_REVIEWER_3_SOURCE_PACKET.csv` unchanged. For each template row, use the identical `review_case_id` to inspect source evidence, transformed profile, condition context, criterion anchors, cited IDs, and rationale.
4. Fill all six component fields with `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A`. Fill `overall_semantic_judgment` with exactly one protocol label.
5. Add relevant evidence IDs in `reviewer_evidence_references`. Every non-`JUSTIFIED` judgment needs a substantive explanation in `explanation_if_not_justified`. Explain any context or source limitation; do not fabricate or reconstruct evidence.
6. Do not assign or infer a numeric model score, recommendation, or new candidate score. Those fields are withheld. Do not rewrite the model rationale.
7. Complete reviewer ID, UTC timestamp, and both attestations. The independence attestation must state that you are not an author of an earlier review pass and have no prior exposure to its judgments. The prior-materials attestation must state that you did not consult earlier human/AI assessments or reconciliation materials.
8. Return one completed CSV containing the same 200 unique IDs. Preserve a read-only copy and do not send it to the other reviewer or discuss judgments until the coordinator locks it.

Use `JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, or `UNABLE_TO_ASSESS`. Labels mean: faithfully supported; partly supported with material overreach/omission; inadequately supported; materially contradicted by source; insufficient packet context; or unable to make a reliable judgment, respectively.
