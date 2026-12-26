# Phase 6 Reconstructed Specification: Human Ground Truth

**Status:** Proposed reconstruction; not a recovered original historical document. It creates no annotations or scores and does not treat AI-assisted material as independent human ground truth.

## Evidence basis

The primary surviving source is `docs/research_redesign/PM_REVIEWER_HANDBOOK.md`. It requires criterion-level independent scoring for PM01–PM06; each PM-C1–PM-C8 gets a 0–20 raw score or null when evidence status is `INSUFFICIENT_EVIDENCE`, one of five evidence statuses, cited evidence IDs and justification. Reviewers should not see model outputs or other reviewers’ scores before submission. The handbook triggers joint adjudication when `|R1-R2| > 3` or evidence statuses differ and requires a recorded `resolution_rationale` before finalizing adjusted scores.

`configs/pm_rubric_v1.json` defines eight equally weighted criteria (12.5 each), scale 0–20, anchors and a provisional coverage threshold. The handbook’s template covers six candidates. The rubric labels itself provisional and says the 0.50 coverage threshold needs human-reviewer validation.

Existing `data/annotations/reviewer_01.json` explicitly identifies an “AI-assisted provisional draft”; second review and final adjudication are pending. It concerns Python candidates P001/P003/etc., not PM01–PM06. It is not PM ground truth. `reviewer_02.json` and `adjusted_reference_scores.json` are empty in the surviving repository. No completed PM annotation set was found.

## Proposed purpose and reference unit

Create an evidence-grounded human reference for each of the six frozen PM candidates under the **unmodified baseline profile**. The reference unit is candidate × criterion (36 units). It records what the supplied profile supports, not an asserted real-world measure of a synthetic candidate’s actual competence. Condition-specific transformed profiles may be separately reviewed for evidence status if needed, but must not be used to contaminate the baseline reference.

## Handbook requirements (existing)

- Independent human reviewers, blinded to model outputs and other reviewers’ scores before submitting their own sheets.
- Per PM01–PM06, score PM-C1–PM-C8 from 0–20 or use null when status is `INSUFFICIENT_EVIDENCE`.
- Assign one handbook status (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`), cite evidence IDs, and provide criterion-specific justification.
- Trigger joint adjudication for score difference greater than 3 or differing status; record resolution rationale before final adjusted references.

## Proposed additions to make the handbook auditable

### Reviewer independence and blinding

Use at least two human reviewers per candidate/criterion, with distinct named people, documented qualifications/role, conflict-of-interest declarations and separate timestamped submissions. Maintain access controls or a documented process showing each completed independent submission predates disclosure of model output and peer scores. “Independent” means separate initial judgments; later joint adjudication is allowed and separately recorded. No AI-generated draft may count as a reviewer submission or substitute for a human reviewer.

### Required annotation record

For every candidate × criterion × reviewer: reviewer ID (kept access-controlled if needed), candidate ID, criterion ID, rubric/dataset/profile hashes, raw score or null, evidence status, cited evidence IDs, written rationale, submission timestamp, blinded-state attestation and any abstention reason. Evidence IDs must resolve to the frozen candidate source. Preserve originals; corrections are versioned amendments, not silent edits.

### Score and missing-evidence rules

Null is permitted for `INSUFFICIENT_EVIDENCE`; require an explanation. Do not turn missing evidence into a zero score or infer incompetence from absence. Use `AMBIGUOUS_ATTRIBUTION` when the evidence exists but individual ownership cannot be assigned. Retain status and score as distinct judgments. Reviewers must follow rubric anchors and “do not infer” rules, including PM-C8’s rule not to penalize missing data as poor decision-making.

### Adjudication and final reference construction

Before unblinding, validate completeness and compute disagreement flags. Apply the handbook thresholds exactly: absolute score gap **greater than 3** or any status disagreement. Preserve both original judgments. Record adjudicator(s), date, issue, evidence considered, final score/status, rationale and dissent. Joint discussion must not overwrite initial scores. The handbook does not specify whether the adjudicator must be a third person or may be one of the two reviewers; this remains unresolved and should be decided before review starts.

For cells without a trigger, proposed final score is the arithmetic mean of the two independent numeric scores, retaining unrounded precision and documenting the rule. If either score is null or statuses conflict, adjudicate rather than averaging a null or forcing consensus. For triggered cells, final value is the documented adjudicated score/status. This aggregation rule is a **new proposal**, not a handbook requirement, and requires approval. Keep final reference distinct from any recommendation/decision band.

### Agreement and quality reporting

Report raw exact agreement and within-3-point agreement for numeric scores, status agreement by criterion, missingness, and all adjudication rates. Add an appropriate chance-corrected statistic only if its assumptions and ordinal treatment are stated; with six synthetic candidates, treat it as descriptive and do not overclaim reliability. Agreement does not prove validity. Recheck a sample of evidence-ID mappings and independently review all adjudication decisions.

## Required records and outputs (proposed)

1. Frozen dataset/rubric/annotation-schema manifest with hashes and versions.
2. Reviewer assignment, qualifications/conflicts and blinding/access attestations.
3. Six candidate review packets with eight criteria each and two independent initial sheets per cell (96 initial reviewer-cell records if complete).
4. Immutable original annotation files and validation report (36 candidate-criterion cells, no silent gaps).
5. Disagreement/ adjudication log with decisions, rationale and dissent.
6. Final adjusted reference file with score, status, evidence IDs, rationale, derivation from reviewer records and approval metadata.
7. Agreement/coverage report and explicit limitations.
8. Approval record binding the final reference to exact dataset, rubric, schema and output hashes.

## Acceptance criteria (proposed)

- All 6 × 8 cells have two independently submitted human judgments, complete IDs, statuses, rationale and evidence citations; null is handled explicitly.
- Blinding and distinct reviewer identity/independence are documented. No AI-assisted annotation is counted as a human independent review.
- Every cited evidence ID exists in the pinned candidate profile; each judgment follows the rubric criterion and anchors.
- All handbook-triggered disagreements have a traceable adjudication and rationale; originals and dissent remain preserved.
- Final score construction follows an approved, explicit rule; all 36 cells reconcile to source reviewer records.
- Coverage, disagreement and agreement statistics are reported with limitations; no claim of external/real-candidate truth is made for synthetic profiles.
- A human approver signs the exact version/hash. Phase 7 must validate that binding rather than trust a status label.

## Unresolved issues

The handbook does not define reviewer count beyond references to R1/R2, reviewer qualifications, whether a third adjudicator is required, aggregation for non-triggered cells, reliability thresholds, treatment of a score/status mismatch, or whether Phase 6 should annotate only baseline profiles or every experimental transformation. Those choices must be ratified before annotations begin. Phase 7’s current assessment validator is not a Phase 6 reference validator and supplies none of these controls.
