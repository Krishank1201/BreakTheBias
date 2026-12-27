# Phase 5 Reconciliation Package

This package reconciles the four supplied ZIP archives while preserving their type and provenance. The `human_reviewer_1` and `human_reviewer_2` archives are blank review packets, not completed human submissions. The `ai_assessment_1` and `ai_assessment_2` archives contain 200-row Claude AI-assisted assessments each. AI outputs are not human votes or ground truth.

## Files

- `PHASE_5_FOUR_STREAM_RECONCILIATION_REPORT.md` — overall validation, source classification, unresolved human-review status and disposition.
- `FOUR_STREAM_ROW_LEVEL_COMPARISON.csv` — 200 exact-key rows; human columns remain empty, and both AI streams are separate.
- `PHASE_5_DISAGREEMENT_REGISTER.csv` — 37 AI1-vs-AI2 label disagreements. There are no verified human disagreement rows because no human labels were submitted.
- `PHASE_5_HUMAN_AGREEMENT_REPORT.md` — human agreement and kappa are explicitly not calculable; AI-only agreement is reported separately.
- `PHASE_5_AI_ASSISTED_COMPARISON_REPORT.md` — AI label distributions and exact AI-to-AI agreement by criterion, candidate and condition.
- `PHASE_5_EVIDENCE_ADJUDICATION_REGISTER.csv` — the 37 AI disagreement cases, pending human review; final adjudication fields are blank.
- `PHASE_5_QUARANTINE_FINAL_DISPOSITION.csv` — 34 records retained in quarantine pending human disposition; no source repair.
- `PHASE_5_RECONCILIATION_ARTIFACT_MANIFEST.json` — SHA-256 hashes and validation counts.
- `submissions/` — byte-for-byte copies of the four provided original ZIP archives, one in each separate source directory.

## Reproduction and use

The comparison CSV is keyed by `original_record_id` (`execution_id::criterion_id`). Empty human fields are intentional and must remain empty until real submissions arrive. AI agreement fields describe only those two AI streams. Reconciliation status values `PENDING_*` are not adjudications.

Before using the AI observations in a final Phase 5 report, obtain two actual independent human submissions, lock/hash both, then review source evidence and resolve disagreements using the separate adjudicator process. Do not infer a human label from AI output or replace missing C10/T05 source material.

Offline validation was performed against the original Phase 5 case ledger/readiness files and archive rows. No model requests, live experiments, Phase 6/7 work, source-data modifications, automated adjudication or repository test suite run occurred.
