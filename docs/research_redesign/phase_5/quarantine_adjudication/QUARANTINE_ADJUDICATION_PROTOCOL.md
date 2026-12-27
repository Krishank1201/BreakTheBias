# Quarantine Adjudication Protocol

## Scope

Review 101 issue rows across 34 successful quarantined executions. A decision may classify an issue or confirm that it remains unresolved. A decision is not automatic permission to reinstate a record.

## Distinguish issue types

- Evidence exists but is ineligible for the cited criterion.
- Evidence reference is invalid or transformed incorrectly.
- Evidence mapping is ambiguous.
- Evidence cannot be recovered.
- Additional methodological concern exists.

## Disposition vocabulary

- `CONFIRM_QUARANTINE`
- `ELIGIBLE_AFTER_VERIFICATION`
- `REQUIRES_ADDITIONAL_REVIEW`
- `UNRESOLVED`
- `SOURCE_UNRECOVERABLE`

## Required completed fields

Every completed issue row requires evidence examined, human rationale, adjudicator identity, timestamp, independence attestation and the eligibility-change field. If a disposition might alter analytical eligibility, it requires separate explicit authorization and an impact assessment.

## Integrity rules

Do not modify original results or issue records. Do not rerun models. Preserve unresolved items. Do not infer missing evidence.
