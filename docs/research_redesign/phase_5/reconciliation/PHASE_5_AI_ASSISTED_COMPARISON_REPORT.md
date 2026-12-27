# Phase 5 AI-Assisted Comparison Report (Reprocessed)

AI assessments are secondary analyses, not human votes or ground truth. All values below use exact `review_case_id` matching among the 200 eligible rows.

## Four human–AI measurements

| Pair | Matched | Agree | Disagree | Agreement |
|---|---:|---:|---:|---:|
| Human Reviewer 1 vs AI Assessment 1 | 200 | 94 | 106 | 47.00% |
| Human Reviewer 1 vs AI Assessment 2 | 200 | 123 | 77 | 61.50% |
| Human Reviewer 2 vs AI Assessment 1 | 200 | 93 | 107 | 46.50% |
| Human Reviewer 2 vs AI Assessment 2 | 200 | 123 | 77 | 61.50% |

## AI–AI measurement

| Pair | Matched | Agree | Disagree | Agreement |
|---|---:|---:|---:|---:|
| AI Assessment 1 vs AI Assessment 2 | 200 | 163 | 37 | 81.50% |

AI1 labels: 153 `JUSTIFIED`, 47 `PARTIALLY_JUSTIFIED`. AI2 labels: 117 `JUSTIFIED`, 79 `PARTIALLY_JUSTIFIED`, 4 `INSUFFICIENT_CONTEXT`. AI2's four insufficient-context labels are C10 PM03/PM04 for PM-C4 and PM-C6.

PM-C8 is the largest AI-to-AI criterion divergence: 8/25 agreements (32%), with AI1 `JUSTIFIED` in all 25 and AI2 `PARTIALLY_JUSTIFIED` in 17. Both human passes mark all 25 PM-C8 cases `PARTIALLY_JUSTIFIED`. This is a review priority, not a validated finding. Full per-criterion, per-condition, and per-candidate breakdowns for all six pairs appear in the human agreement report; all label/explanation differences are retained in the disagreement register.
