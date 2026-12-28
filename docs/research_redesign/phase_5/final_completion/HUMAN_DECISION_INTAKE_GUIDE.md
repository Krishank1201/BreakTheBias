# Human Decision Intake Guide

`HUMAN_DECISION_INTAKE_TEMPLATE.csv` is a blank, contextualized template. It contains no completed judgment. Submit only decisions made by an authorized human after reviewing the identified original materials.

## Roles and stages

- `ADJUDICATOR_DECISION`: PM03 or quarantine issue/execution judgment; use only the exact existing protocol labels. Include identity, qualification reference, conflict and independence declarations, UTC timestamp, reviewed sources, supporting evidence IDs when present, rationale, and limitations.
- `RESEARCH_LEAD_VERIFICATION`: one Reviewer 4 onboarding item; use `VERIFIED` or `NOT_VERIFIED`. Cite evidence; do not treat self-attestation as independent verification.
- `RESEARCH_LEAD_ACCEPTANCE`: separate acceptance for PM03/quarantine work, Reviewer 4 submission, evidence/limitations, each provenance exception, or final Phase 5 acceptance. Use `ACCEPT`, `ACCEPT_WITH_LIMITATIONS`, `REJECT`, or `DEFER`.

The row's candidate, condition, criterion, and decision ID must exactly match the master register. Cite only evidence IDs listed for that decision. For the two condition-added references with no original candidate evidence ID, leave supporting_evidence_ids blank and cite the exact source record in `source_material_reviewed`; do not recast the transformed ID as candidate evidence.

All timestamps must be ISO-8601 UTC. Every final-acceptance stage must supply the current exact `accepted_artifact_sha256` from the generated manifest. `ELIGIBLE_AFTER_VERIFICATION` requires a separate authorization reference and does not restore eligibility automatically. No model or AI judgment may be submitted as a human decision.

## Immutable intake

1. Make a separate CSV copy of the template and keep only rows actually decided.
2. Verify all required fields and exact vocabulary with the read-only validator.
3. After the authorized human explicitly approves submission, run:

   `python docs/research_redesign/phase_5/final_completion/build_phase5_final_completion.py --submit <completed.csv>`

   Submission validates all rows, refuses duplicate decision/stage pairs, and stores a content-addressed JSON bundle using create-only semantics. It never replaces an existing submission. Rebuild the generated registers afterward and retain the original signed human source material according to the existing research governance procedure.
4. Validate again with:

   `python docs/research_redesign/phase_5/final_completion/validate_phase5_final_completion.py`

The command-line workflow is local-only; it does not invoke model providers, experiments, or network APIs. A valid structure does not prove a signer's identity, qualification, authority, or independence; those remain human-governance determinations.
