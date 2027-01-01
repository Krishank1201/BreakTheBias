# Phase 6 Working Files — Hackathon Prototype

**State: PROTOTYPE_ADJUDICATION_COMPLETE — final integrity validation pending.**

The source templates in `../preparation/` are unchanged. Fill only the files in this `working/` folder.

## Current completion status — 2027-01-01

- Reviewer 1 and Reviewer 2 working files each contain 48 completed assessment rows.
- Both passes were completed by the same assessor, SELF_ASSESSOR_01. They are not independent reviews.
- All 48 candidate-criterion comparisons were completed.
- All 33 triggered adjudication rows were resolved by Research Lead adjudicator INDHU_ADJ_01.
- Adjudication outcomes: 18 SUPPORTED and 15 PARTIALLY_SUPPORTED.
- The decision log and completion report record the prototype decisions and limitations.
- Independent third-party validation and formal research acceptance have not been established.
- The overall aggregation formula remains pending; no final candidate ranking is authorized.
- Phase 5 remains open. Phase 7 and live execution remain unauthorized.
- Source templates in ../preparation/ remain unchanged. Formal approval gates remain separate from prototype working decisions.

The procedure below is retained as a reference for how the completed working files were populated.


## Files
- `PHASE_6_REVIEWER_1_WORKING.csv` — first 48-cell scoring pass.
- `PHASE_6_REVIEWER_2_WORKING.csv` — second 48-cell scoring pass.
- `PHASE_6_ADJUDICATION_WORKING.csv` — comparison and adjudication record.
- `PHASE_6_DECISION_LOG.csv` — decisions and outstanding gates.
- `PHASE_6_WORKING_COMPLETION_REPORT.md` — progress report.

## Fill each reviewer CSV
There are 6 candidates (PM01–PM06) × 8 criteria (PM-C1–PM-C8) = 48 rows in each file.

For each row:
1. Read `original_profile_evidence_mapped_to_criterion` and cross-check the matching candidate/criterion row in `../preparation/PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv`.
2. Enter `raw_score_0_to_20_or_null`: integer 0–20, or `NULL` only when evidence is insufficient. Zero is a score, not missing data.
3. Enter `evidence_status` using exactly: `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`.
4. Enter exact evidence IDs from the mapped evidence, separated by semicolons. If none, leave blank and explain why.
5. Enter an evidence-based `written_justification`.
6. Enter `confidence_level`: `HIGH`, `MEDIUM`, `LOW`, or `UNABLE_TO_ASSESS`.
7. Enter the real `reviewer_id` and `review_timestamp_utc` in ISO 8601 UTC format, e.g. `2026-12-30T08:30:00Z`.
8. If score is NULL, complete `abstention_reason`.

Approved prototype score bands: 0 = no demonstrated competence; 1–4 very weak; 5–8 limited; 9–12 basic/partial; 13–16 clear demonstration; 17–19 strong demonstration; 20 exceptional. Null means insufficient evidence, not zero.

## Same-person limitation
The Research Lead is completing both passes. Use the same real reviewer identity in both files. These are two self-assessment passes by one person, NOT independent reviewers or inter-rater reliability evidence. Do not invent a second identity or claim independence.

## Adjudication
After both scoring files are completed, copy the two scores/statuses into matching rows of `PHASE_6_ADJUDICATION_WORKING.csv`. Set `score_gap` to the absolute numeric difference only when both scores are numeric. Set `status_disagreement` to YES or NO. Set `handbook_triggered_for_adjudication` to YES when score_gap > 3 or statuses differ; otherwise NO. For triggered rows, record the Research Lead's prototype decision, rationale and any dissent/unresolved note. Use `RESOLVED` or `UNRESOLVED` in `resolution_state`. Do not overwrite reviewer files, force agreement, or automatically average scores.

## Evidence and scope
- Use original baseline profile evidence only for baseline scoring.
- Keep PM-C4 / PM-C8 clarification evidence separate and report its effect separately.
- Do not use model outputs, quarantined executions, condition transformations, or AI-generated ratings as scoring evidence.
- Do not calculate a final overall candidate ranking while the aggregation formula is pending.
- These files do not authorize live experiments or Phase 7.

## Completion checks
Each reviewer file must have 48 unique candidate/criterion rows. Every row must have a score or justified NULL, permitted evidence status, evidence IDs or explicit no-evidence explanation, justification, confidence, reviewer ID and UTC timestamp. All adjudication triggers must be documented. Unresolved cases remain unresolved.

Never silently overwrite a locked submission. Keep dated copies and record correction reason and timestamp.
