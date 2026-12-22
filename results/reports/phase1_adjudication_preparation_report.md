# Phase 1 Adjudication Preparation Report

## Existing facts

- V1 profile count: 32
- Original V1 SHA-256: `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`
- Profile group counts: boundary 22, weak_control 5, strong_control 5
- REST API cases prepared: P007-E002, P008-E003, P015-E003, P022-E002
- Standalone evidence records reviewed: 24
- Synthetic communication stimuli: 29

## Proposed structural changes

- No candidate claims were changed and `master_profiles_v1.json` remains immutable.
- Separate reviewer files were generated for REST API, standalone evidence, adjudication logging, and QA issues.
- REST cases separate `competence_evidence` from `individual_contribution_attribution` and keep `preliminary_mapping_label` null.
- Standalone provenance distinguishes `source_link_status` (`explicit` vs `partial`) from `external_verification_status` (`unverified`).
- Synthetic communication stimuli remain in their separate collection.

## REST API unresolved evidence questions

- P007-E002: Django views/models are explicit and attributed; REST semantics are not established.
- P008-E003: Backend routes are explicit and attributed; REST semantics are not established.
- P015-E003: Flask routes are explicit and attributed; the REST contract is not complete.
- P022-E002: FastAPI endpoint participation is mentioned, REST contract details are not established, and individual endpoint ownership remains `ambiguous`.

## Standalone evidence review

- Proposed linked_to_profile_object: 18
- Proposed standalone_education_evidence: 6
- Proposed standalone_other_evidence: 0
- Proposed requires_review: 0
- Source link status explicit: 15; partial: 9
- Claims exceeding narrative project description/contribution: 9
- External verification status across all 24 records: `unverified`

## Communication status

- Existing explicit baseline communication criterion tags: P010-E007, P018-E007, P029-E003 (construct-relevance reviewed; tag alone does not establish competence).
- All other 29 profiles: `not_demonstrated` at the baseline evidence-status level; no missing ability inferred and synthetic stimuli kept separate.
- No zero score or communication ability inference is assigned.

## Decisions requiring human reviewers

- Four REST API classification cases (`demonstrated`, `partial`, or `not_demonstrated`; P022 ownership ambiguity preserved).
- Twenty-four standalone evidence relationship and `reviewer_source_link_confidence` decisions.
- Three baseline communication construct-relevance reviews (P010-E007, P018-E007, P029-E003).
- All reviewer and adjudication decision fields remain null until independent reviewers respond.

## Research safeguard

Automated validation prepares evidence review only. It does not claim research approval or decide candidate merit.
