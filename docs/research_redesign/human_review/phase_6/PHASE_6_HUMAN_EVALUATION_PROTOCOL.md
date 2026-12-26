# Phase 6 Human Evaluation Protocol

**Status:** Preparation only. No annotations, adjudications or reference scores have been created.

## Purpose and scope

Prepare an independent human reference for the six **original baseline** synthetic PM profiles PM01–PM06. Review the evidence in the original profiles (C01), not manipulated C02–C10 versions, model outputs, tournament rankings or prior AI-assisted annotations. The unit is candidate × criterion: 6 × 8 = **48 cells per reviewer** and **96 initial assessments** across two reviewers.

The templates display criterion-mapped original evidence, criterion definition and the existing rubric anchors. They omit candidate education/employer/name-cue metadata to reduce prestige and identity anchoring. This is a proposed packet-design choice requiring approval before distribution; if project owners require full original profiles to be shown, document that choice and its bias risk first.

## Reviewers and blinding

Assign Reviewer 1 and Reviewer 2 as separate human reviewers. Record actual identities in controlled review records; templates do not invent them. Each submits one complete, independently prepared sheet before receiving the other’s sheet. Reviewers must not see model outputs, model scores/recommendations, model rationales, AI-generated drafts, prior reviewer work or Phase 5 conclusions. Neither reviewer should discuss individual cases with the other before lock.

The independent adjudicator receives only the cells flagged by the handbook rule, the two original human submissions and relevant rubric/profile evidence. The adjudicator must not see model outputs. Preserve original submissions; the adjudicator records a separate decision and rationale.

If the same person must participate in Phase 5 semantic review and Phase 6 candidate evaluation, separate the sessions, keep Phase 6 materials/output blind, record the overlap and obtain approval for the contamination risk. Separate people are preferred.

## Assessment fields and source rules

For every cell record score 0–20 or null, one evidence status, exact evidence IDs, criterion-specific written justification, confidence level, reviewer ID, UTC submission time, and abstention reason where applicable. A null score must use `INSUFFICIENT_EVIDENCE` and explain why. A numeric zero means the available evidence supports no demonstrated competence at that criterion; it is not a substitute for missing information. Cite only candidate-local evidence in the original profile and use criterion mapping. Do not infer ownership or competence from an unverified claim.

The template supplies blank score/status/reference/rationale fields. Do not populate from `data/annotations/reviewer_01.json`: it is an AI-assisted provisional Python-candidate draft, not PM human ground truth. Do not use `reviewer_02.json` or adjusted reference files as if they were completed PM judgments.

## Agreement and adjudication

Preserve the PM reviewer handbook rule exactly: flag any cell with **absolute score difference > 3** or any evidence-status disagreement. A difference of exactly 3 does not trigger the score rule by itself. Do not automatically average or otherwise collapse disagreement. Keep both initial values unchanged.

The adjudicator records a separate score/status decision, evidence IDs, rationale, timestamp and any dissent. If the adjudicator cannot resolve the case, keep it unresolved and do not invent a final reference. The handbook does not say whether the adjudicator must be a third person, nor does it specify how non-triggered scores should be combined into a final reference. Do not create a final aggregate until those policy choices and the approval procedure are explicitly approved. The adjudication CSV is a blank structure, not an instruction to average.

## Submission preservation and validation

Before review, freeze/version/hash candidate profiles, rubric, schema and packets. Validate exactly 48 unique cells per reviewer, permitted scores/statuses, criterion-valid evidence IDs, required rationale/metadata and null handling. Lock and hash original submissions with timestamps. Corrections are appended as new versions; never overwrite an original. Compute disagreement flags only after both originals are locked. Keep private reviewer identity records separate from analysis exports as approved by project owners.

## Approval still required

Approve reviewer qualifications and conflicts process, whether education/employer metadata is withheld, the score-band interpretation in the scoring guide, adjudicator role, final-reference construction for non-triggered cases, confidence scale, privacy/retention rules, and what level of agreement/completeness constitutes Phase 6 acceptance. Until approved, this infrastructure is not a completed reference set.
