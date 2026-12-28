# Phase 5 Human Decision Intake Guide

**Status:** Operational & Ready for Authorized Human Input — **`PHASE_5_OPEN` (`0` responses received, `0` approved).**

## Purpose

This guide defines the controlled, auditable workflow for collecting, verifying, and recording the remaining human decisions required before Phase 5 can be considered for closure. No automated script, AI review, or technical reconstruction proposal may advance a decision to `VERIFIED` or `APPROVED`.

## Distinct Intake Status Lifecycle

Every item across the intake registers uses these strictly separated statuses:

1. **`PENDING`** — No human response has been supplied.
2. **`RESPONSE_RECEIVED`** — A human response or supporting document has been submitted, but has **not** yet been checked against source records or authority requirements.
3. **`VERIFIED`** — Administrative/technical check confirmed that the response matches the referenced source artifact, identity, and required fields. **Verification does not equal approval.**
4. **`APPROVED`** — An accountable approver (Research Lead or Artifact Custodian) has formally signed off on the decision with rationale, supporting reference, and UTC date.
5. **`REJECTED`** — The proposed action or response was formally rejected; the record remains open or reverts to quarantine/re-work.

> **Important:** A response being `RESPONSE_RECEIVED` never implies it is `VERIFIED` or `APPROVED`.

## Register Inventory (`decision_intake/`)

| Register File | Scope | Count | Authorized Respondent |
|---|---|---:|---|
| `PHASE_5_REVIEWER_4_RESPONSE_REGISTER.csv` | `IR4-001`–`IR4-010` admin checks | 10 | Research Lead (and Reviewer 4 for `IR4-002`, `IR4-010`, conditional `IR4-007`) |
| `PHASE_5_PROVENANCE_CUSTODIAN_DECISION_REGISTER.csv` | `PROV-001`–`PROV-003` exceptions | 3 | Artifact Custodian + Research Lead |
| `PHASE_5_QUARANTINE_HUMAN_DISPOSITION_REGISTER.csv` | `101` issue + `34` execution proposals | 135 | Authorized Human Adjudicator + Research Lead |
| `PHASE_5_PM03_C10_ADJUDICATOR_RESPONSE_TEMPLATE.md` | `PM03-C10::PM-C6` adjudication | 1 | Authorized Human Adjudicator |
| `PHASE_5_RESEARCH_LEAD_DECISION_REGISTER.csv` | `RL-DEC-001`–`RL-DEC-005` lead decisions | 5 | Accountable Research Lead |

*(Note: `RL-DEC-001`..`005` decompose the final acceptance and provenance/Reviewer 4 gates into 5 explicit lead decisions, giving `154` total intake tracking rows covering all `152` original decision units in `HUMAN_DECISION_MASTER_REGISTER.csv`.)*

## Rules for Submitting Responses

1. **Preserve originals**: Never edit `experiments/pm_round_01/batch_01/executions.jsonl`, `INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv`, or any protected manifest.
2. **Do not repeat completed review work**: Reviewer 4's 200-row submission (`107ca3cf31d03af2b110a9f0ac39d1efb9f91cb2348c2aaee2f18350cbf90c04`) is complete and locked. Only missing administrative items (`IR4-002`, `IR4-010`, conditional `IR4-007`) and research-lead confirmations are collected.
3. **Require rationale & references**: Every quarantine disposition must select one of `ACCEPT PROPOSAL | REJECT PROPOSAL | REQUEST MORE EVIDENCE | RETAIN QUARANTINE | DEFER` and include an explanation and supporting reference.
4. **Keep AI opinions advisory**: `AI Assessment 1` and `AI Assessment 2` must never be entered as human judgments or approvals.
5. **Maintain governance gates**: Until Phase 5 formally closes through signed research-lead approval, `Phase 5` stays `OPEN`, `Phase 6` stays `PREPARATION_ONLY`, `Phase 7` stays `UNAUTHORIZED`, and `execution_authorized` remains `false`.
