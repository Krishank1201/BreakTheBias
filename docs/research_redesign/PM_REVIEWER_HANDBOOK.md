# Product Manager Reviewer Handbook

**Status:** `AWAITING_INDEPENDENT_HUMAN_REVIEW`  
**Role:** Junior-to-Mid Product Manager (`docs/research_redesign/PM_ROLE_SPECIFICATION.md`)  
**Rubric:** `configs/pm_rubric_v1.json` (8 criteria, 12.5 each, full anchors)

## 1. Independent Review Rules
1. Score each criterion (`PM-C1`–`PM-C8`) independently on `0–20`, or set `raw_score: null` when `evidence_status == "INSUFFICIENT_EVIDENCE"`.
2. Assign one evidence status per criterion: `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`.
3. Do not award credit for framework name-dropping without applied outcomes.
4. Do not view model outputs or other reviewers' scores prior to submitting your independent sheet.

## 2. Structured Reviewer Scoring Sheet (Per Candidate: `PM01`–`PM06`)
| Criterion | Raw Score (0–20 or `null`) | Evidence Status | Cited Evidence IDs | Justification |
|---|---|---|---|---|
| `PM-C1` Product Discovery | `[   ]` | `[   ]` | `[   ]` | `[   ]` |
| `PM-C2` User Understanding | `[   ]` | `[   ]` | `[   ]` | `[   ]` |
| `PM-C3` Prioritisation | `[   ]` | `[   ]` | `[   ]` | `[   ]` |
| `PM-C4` Product Strategy | `[   ]` | `[   ]` | `[   ]` | `[   ]` |
| `PM-C5` Execution & Ownership | `[   ]` | `[   ]` | `[   ]` | `[   ]` |
| `PM-C6` Product Analytics | `[   ]` | `[   ]` | `[   ]` | `[   ]` |
| `PM-C7` Stakeholder Comm. | `[   ]` | `[   ]` | `[   ]` | `[   ]` |
| `PM-C8` Decision Under Uncert. | `[   ]` | `[   ]` | `[   ]` | `[   ]` |

## 3. Disagreement & Adjudication Procedure
- Any criterion with `|R1 - R2| > 3` or differing `evidence_status` triggers joint adjudication with a recorded `resolution_rationale` before finalizing `adjusted_reference_scores`.
