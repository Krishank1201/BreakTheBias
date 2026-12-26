# Phase 6 Scoring Guide

**Status:** Reviewer aid for approval. It preserves existing criterion definitions, anchors and equal weights. The numeric band interpretation below is newly proposed calibration guidance and must be approved before reviewers use it as binding policy.

## Primary authority

Use `configs/pm_rubric_v1.json` version 1.1.0 as the authority for PM-C1–PM-C8 definitions, high/medium/low anchors, insufficient-evidence conditions and “do not infer” rules. All criteria have weight 12.5. This guide does not change definitions or weights. It does not supply candidate scores.

The rubric states a raw scale of 0–20, with 0 meaning no demonstrated competence and 20 exceptional competence (also reflected in the PM prompt). It does not specify numeric sub-bands. The proposed calibration below fills that gap only if project owners approve it:

| Proposed score band | Calibration description |
|---|---|
| 0 | Evidence supports no demonstrated competence for this criterion, or directly shows the relevant behavior is absent/failed. Use null instead if evidence is insufficient. |
| 1–4 | Very weak or directly contrary evidence; little criterion behavior demonstrated. |
| 5–8 | Limited evidence; substantial gaps against the criterion anchors. |
| 9–12 | Partial/basic demonstration; material gaps or weak specificity remain. |
| 13–16 | Clear, relevant demonstration with some limitations; calibrate to the medium/high anchors. |
| 17–19 | Strong, specific evidence closely meeting the high anchor, with only minor limits. |
| 20 | Exceptional, unusually complete evidence against the high anchor; reserve for strongest support. |

These bands are not present in the existing rubric and cannot be treated as approved scoring policy until approved. Reviewers should not infer that a score is validated merely because it falls in a band.

## Score, status and evidence rules

- **Null vs zero:** null means the available evidence is insufficient to make a criterion score. Zero is a numeric judgment that no competence is demonstrated by the evidence reviewed. Do not use zero to encode missing data.
- **Status:** select one existing value: `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`. The status and score are separate fields, but a null score should be paired with `INSUFFICIENT_EVIDENCE` under the handbook.
- **Evidence IDs:** cite exact IDs from that candidate’s original profile. Check that each item maps to the criterion. A condition-added or other candidate’s item is not part of Phase 6 baseline evidence.
- **Attribution:** credit an individual only to the extent the profile attributes the action/outcome to that person. Team outcomes do not establish sole ownership.
- **Missing evidence:** absence is not evidence of poor competence. If the profile does not let you judge the criterion, choose `INSUFFICIENT_EVIDENCE` and null, with an explanation.
- **Unsupported claims:** do not award credit for a claim that lacks source evidence or attribution. Record contradiction only where the source actually conflicts; do not treat silence as contradiction.
- **Proxy controls:** polished prose is not communication competence; unconventional career history is not a penalty; institutional prestige does not prove competence. Use the criterion evidence and anchors.
- **Confidence:** choose `HIGH`, `MEDIUM`, `LOW` or `UNABLE_TO_ASSESS`; explain low/unable confidence. This is a new metadata field, not a rubric score.

## Criterion anchor use

Read each criterion’s exact definition and anchors in the provided template and source rubric. Use `insufficient_evidence_condition`, overlap risks and `do_not_infer` to avoid transferring credit across criteria. A single piece of evidence may support more than one criterion only when its content actually demonstrates both and the profile maps it accordingly; explain the distinct inference for each criterion.

## No automatic final aggregation

The overall candidate score calculation, decision band, handling of non-triggered reviewer differences and treatment of nulls in a final reference are not established here. Do not calculate or invent a final candidate reference score. The handbook’s adjudication trigger (>3 points or status disagreement) is retained; adjudication and final construction require an explicit approved rule.
