# Independent Reviewer 4 Protocol

**Purpose.** Independently assess whether the 200 recorded model rationales are supported by the supplied criterion evidence and condition context. This is a semantic evidence-review process, not a candidate score, human ground truth, or research consensus.

## Scope

Review exactly 200 criterion-level records in `INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv`, one per eligible execution and criterion pair. Use the matching `review_case_id` to inspect `INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv`. Quarantined records and failed executions are outside scope.

## Independence

Independent Reviewer 4 must be a genuinely different person from the H1, H2 and H3 pass participants. The reviewer must not participate in earlier assessments, consult earlier judgments or reconcile cases before submission. Research-team independence and prior-project-exposure absence are separate screening questions.

## Blinding

The coordinator must not expose earlier human judgments, AI judgments, adjudications, agreement statistics, model raw scores, aggregate scores or recommendations. The package necessarily exposes model evidence citations and rationale because the task is to assess their justification. This rationale is review material, not an answer key.

## Process

Work from the source packet only. Complete every component field, one overall semantic label, and evidence references. For every label other than `JUSTIFIED`, provide a substantive mismatch or limitation explanation. Preserve the original rationale and source records.

## Labels

Use `JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, or `UNABLE_TO_ASSESS`.

## Component fields

Use `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A` for evidence existence/candidate correctness, criterion relevance, attribution, rationale fidelity, uncertainty representation and conclusion strength.

## Submission preservation

Submit a read-only completed template with all 200 rows, name/signature or approved identifier, timestamp and attestations. Do not edit the source packet. Corrections are separate versioned submissions with reasons and timestamps.

No reconciliation may occur before the coordinator locks this submission. No adjudication or Phase 5 closure is performed by this package.
