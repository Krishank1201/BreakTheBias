# Quarantine Human Adjudication Guide

## Scope and status

Use the existing Phase 5 quarantine protocol for the 101 source-identified issues across 34 executions. This package supplies mechanical source findings only; it records **no human dispositions** and grants no eligibility or recovery authority.

## Required review per issue

Review the referenced source evidence, candidate attribution, criterion mapping, condition transformation, stored model reference/rationale, impact assessment and recoverability limitation. Record the evidence actually examined and explain the decision from those sources. The mechanical classification and impact label are not a human outcome.

## Permitted disposition vocabulary

Use only the existing labels:

- `CONFIRM_QUARANTINE`
- `ELIGIBLE_AFTER_VERIFICATION`
- `REQUIRES_ADDITIONAL_REVIEW`
- `UNRESOLVED`
- `SOURCE_UNRECOVERABLE`

Follow the existing [protocol](QUARANTINE_ADJUDICATION_PROTOCOL.md) and [decision guide](QUARANTINE_ADJUDICATION_DECISION_GUIDE.md). Do not use a new label or infer a majority consensus.

## Mandatory completed fields and authorization

The existing protocol requires evidence examined, human rationale, adjudicator identity, timestamp, independence attestation, and an eligibility-change field. The register also provides blank fields for source existence, attribution, criterion eligibility, reference validity, recoverability, impact, supporting evidence, limitations, qualification/conflict declaration, and separate research-lead acceptance. Complete them only as authorized human judgments.

The protocol defines **no reviewer confidence scale**; none is added. Research-lead acceptance is distinct from an adjudicator's issue decision. Any eligibility change requires separate explicit authorization and documented impact assessment. No disposition automatically restores a record to the eligible dataset.

## Uncertainty and stop conditions

Do not treat absent evidence as evidence of absence. If evidence, candidate linkage, transformation provenance, criterion boundary or historical context cannot be resolved, use an existing unresolved/review disposition as appropriate and document the limitation. Do not rerun a model, rewrite historical outputs, or infer a corrected score.

Phase 5 remains OPEN. Quarantined records remain excluded pending authorized human decisions and research-lead acceptance.
