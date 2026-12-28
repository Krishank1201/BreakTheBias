# Phase 5 Final Completion Playbook

## Purpose and limits

This directory is the single navigation and control center for completing Phase 5. It integrates the previously prepared PM03 adjudication, quarantine disposition, Reviewer 4 reconciliation, closure audit, and provenance records by reference; it does not replace or rewrite them.

The package is preparation and decision intake only. Phase 5 stays `OPEN`; Phase 6 stays `PREPARATION_ONLY`; Phase 7 stays `UNAUTHORIZED`; `execution_authorized=false`. No status generated here adjudicates evidence, restores quarantined records, changes a score, or closes research.

## Order of work

1. Research lead verifies Reviewer 4 identity, qualifications, conflict and exposure declarations, independence, and the frozen 200-row submission. H1/H2/H3 are repeated passes by one person; they are not independent reviewers. A structurally valid stream is not proof of qualification or independence.
2. An authorized adjudicator completes PM03-C10 / PM-C6 using the existing source-grounded form and protocol. Research-lead acceptance is a separate stage.
3. An authorized adjudicator decides every one of the 101 issue rows and all 34 execution records using the existing quarantine vocabulary. Research-lead acceptance is separately recorded. No decision automatically restores data.
4. The research lead reviews the evidence/limitations record and the three unresolved provenance questions. Preserve every old manifest and output; document any approved exception.
5. Only when prerequisites are complete may the accountable research lead submit final acceptance bound to the exact `acceptance_snapshot_sha256` in the generated manifest. This tooling still does not update the closure tracker or declare Phase 5 closed.

## Controlling registers

- `PHASE_5_REQUIREMENTS_REGISTER.csv`: five authoritative minimum-closure requirements and source-derived states.
- `PHASE_5_BLOCKER_REGISTER.csv`: open blockers and required evidence.
- `HUMAN_DECISION_MASTER_REGISTER.csv`: 101 issue decisions, 34 execution decisions, PM03, Reviewer 4 checks/acceptance, evidence-limitations acceptance, provenance reviews, and final acceptance.
- `SOURCE_EVIDENCE_AND_PROVENANCE_REGISTER.csv`: source paths, SHA-256, byte size, Git tracking, and protection/relevance flags.
- `PROVENANCE_EXCEPTION_REGISTER.csv`: exact unresolved provenance boundaries and human actions.
- `PHASE_5_FINAL_COMPLETION_STATUS.json`: computed status from these source records and any valid immutable submissions.

## Completion vocabulary

The validator computes only: `PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE`, `PHASE_5_NOT_READY_HUMAN_DECISIONS_PENDING`, `PHASE_5_NOT_READY_PROVENANCE_EXCEPTIONS`, `PHASE_5_NOT_READY_MULTIPLE_BLOCKERS`, or `PHASE_5_INDETERMINATE`. Engineering validation is not research closure.
