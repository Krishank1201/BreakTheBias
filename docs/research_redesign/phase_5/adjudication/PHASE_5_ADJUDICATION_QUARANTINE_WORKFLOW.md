# Phase 5 Adjudication and Quarantine Disposition Workflow

Preparation only: no adjudication outcome or quarantine disposition is entered.

## Pending disagreement

`PM03_C10_PMC6_ADJUDICATION_PACKET.md` and `PHASE_5_PENDING_ADJUDICATION_FORM.csv` contain the source evidence, condition, transformed evidence, rubric, actual raw execution output, and both preserved human labels and notes for `BTB-PM-R01-PM03-C10::PM-C6`. Both passes came from the same person. The outcome is blank. A human adjudicator should record rationale, evidence references, identity, timestamp, and independence attestation without changing source submissions.

## Quarantine packet

`PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv` contains one row per audited reference issue (101 rows). `PHASE_5_QUARANTINE_EXECUTION_INDEX.csv` contains all 34 affected successful execution IDs. Issue-level dispositions, execution-level dispositions, rationales, responsible component attribution, reviewer IDs, and timestamps are blank. Current status is shown as quarantined and excluded from the eligible 200; this packet does not authorize restoration.

Mechanism classes are grounded in source mappings: 99 candidate-local evidence references whose `relevant_criteria` exclude the cited criterion; and two C08-added evidence references whose declared target is PM-C6 but which appear under another criterion. This classifies the observable mismatch, not whether the model or a historical pipeline component is responsible.

## Preserved report discrepancy

The detailed quarantine audit and raw execution outputs show the two C08-added issues as PM02-C08/PM-C5 and PM04-C08/PM-C4, both citing C08-ADDED-E1 (declared target PM-C6). The summary table in `forensic_analysis/BATCH_1_FORENSIC_ANALYSIS_REPORT.md` says PM02-C08 and PM06-C08 under PM-C5. That historical prose conflicts with the detailed audit and raw JSONL. This workflow uses the detailed row-level audit cross-checked against raw outputs and does not edit the historical report. Correct it only through a separate versioned report update.

## Rules

- Review the original criterion and evidence mapping before disposition.
- Keep each issue linked to its original execution, criterion, and evidence ID.
- Do not edit original records, submissions, AI streams, reports, or the eligible 200-row comparison.
- Do not merge quarantined rows into the eligible 200. Any future eligibility change requires a separate approved, versioned decision.
- Record human rationale, reviewer identity, and UTC timestamp for completed decisions.
- Preserve unresolved items and dissent; do not infer model behavior from a reference-integrity issue alone.

Run `python scripts/validate_phase5_adjudication_quarantine_packets.py` for offline coverage, source-reference, blank-field, and hash validation.
