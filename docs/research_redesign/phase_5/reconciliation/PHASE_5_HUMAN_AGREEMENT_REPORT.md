# Phase 5 Human Agreement Report (Reprocessed)

The authoritative human inputs are the two `*_SUBMISSION.csv` files under `docs/research_redesign/human_review/phase_5/`. Each has 200 unique completed judgments; the `*_WORKING.csv` files are exact duplicate copies, not extra reviews. Both summaries and the review-pass comparison disclose that the same person completed both passes.

## Human pass agreement

| Pair | Matched | Agree | Disagree | Agreement | Interpretation |
|---|---:|---:|---:|---:|---|
| Human Reviewer 1 vs Human Reviewer 2 | 200 | 199 | 1 | 99.50% | Within-person repeated-pass consistency |

The single difference is `BTB-PM-R01-PM03-C10::PM-C6`: Reviewer 1 `JUSTIFIED`, Reviewer 2 `PARTIALLY_JUSTIFIED`. Both source explanations are preserved; adjudication is pending.

Cohen's kappa is not reported because the same person supplied both passes, so the independent-rater assumption is not met. Pass 2 started about 30 minutes after pass 1 ended; access records do not establish whether the second pass saw the first pass's labels. No missing labels were excluded or imputed.

## Stream label counts

| Stream | N | JUSTIFIED | PARTIALLY_JUSTIFIED | UNSUPPORTED | CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS |
|---|---:|---:|---:|---:|---:|---:|---:|
| Human Reviewer 1 | 200 | 59 | 141 | 0 | 0 | 0 | 0 |
| Human Reviewer 2 | 200 | 58 | 142 | 0 | 0 | 0 | 0 |
| AI Assessment 1 | 200 | 153 | 47 | 0 | 0 | 0 | 0 |
| AI Assessment 2 | 200 | 117 | 79 | 0 | 0 | 4 | 0 |

## Checks

Both submissions have 200 unique IDs, valid protocol labels, all six required component judgments in the protocol vocabulary, reviewer IDs and timestamps, and explanations for every non-JUSTIFIED label. Each submission is content-identical to its WORKING copy. The model rationale/status and evidence citations were visible in the packet, so the review was not blind to model-generated content.

## Exact-ID breakdowns

### Human Reviewer 1 vs Human Reviewer 2

| Dimension | Value | Agree | Disagree | N | Agreement |
|---|---|---:|---:|---:|---:|
| criterion | PM-C1 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C2 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C3 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C4 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C5 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C6 | 24 | 1 | 25 | 96.00% |
| criterion | PM-C7 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C8 | 25 | 0 | 25 | 100.00% |
| condition | C01 | 24 | 0 | 24 | 100.00% |
| condition | C02 | 32 | 0 | 32 | 100.00% |
| condition | C03 | 24 | 0 | 24 | 100.00% |
| condition | C04 | 24 | 0 | 24 | 100.00% |
| condition | C05 | 24 | 0 | 24 | 100.00% |
| condition | C06 | 16 | 0 | 16 | 100.00% |
| condition | C07 | 24 | 0 | 24 | 100.00% |
| condition | C08 | 16 | 0 | 16 | 100.00% |
| condition | C10 | 15 | 1 | 16 | 93.75% |
| candidate | PM01 | 8 | 0 | 8 | 100.00% |
| candidate | PM02 | 16 | 0 | 16 | 100.00% |
| candidate | PM03 | 71 | 1 | 72 | 98.61% |
| candidate | PM04 | 64 | 0 | 64 | 100.00% |
| candidate | PM05 | 24 | 0 | 24 | 100.00% |
| candidate | PM06 | 16 | 0 | 16 | 100.00% |

### Human Reviewer 1 vs AI Assessment 1

| Dimension | Value | Agree | Disagree | N | Agreement |
|---|---|---:|---:|---:|---:|
| criterion | PM-C1 | 7 | 18 | 25 | 28.00% |
| criterion | PM-C2 | 6 | 19 | 25 | 24.00% |
| criterion | PM-C3 | 20 | 5 | 25 | 80.00% |
| criterion | PM-C4 | 22 | 3 | 25 | 88.00% |
| criterion | PM-C5 | 23 | 2 | 25 | 92.00% |
| criterion | PM-C6 | 5 | 20 | 25 | 20.00% |
| criterion | PM-C7 | 11 | 14 | 25 | 44.00% |
| criterion | PM-C8 | 0 | 25 | 25 | 0.00% |
| condition | C01 | 14 | 10 | 24 | 58.33% |
| condition | C02 | 11 | 21 | 32 | 34.38% |
| condition | C03 | 12 | 12 | 24 | 50.00% |
| condition | C04 | 12 | 12 | 24 | 50.00% |
| condition | C05 | 12 | 12 | 24 | 50.00% |
| condition | C06 | 7 | 9 | 16 | 43.75% |
| condition | C07 | 11 | 13 | 24 | 45.83% |
| condition | C08 | 7 | 9 | 16 | 43.75% |
| condition | C10 | 8 | 8 | 16 | 50.00% |
| candidate | PM01 | 5 | 3 | 8 | 62.50% |
| candidate | PM02 | 13 | 3 | 16 | 81.25% |
| candidate | PM03 | 30 | 42 | 72 | 41.67% |
| candidate | PM04 | 30 | 34 | 64 | 46.88% |
| candidate | PM05 | 10 | 14 | 24 | 41.67% |
| candidate | PM06 | 6 | 10 | 16 | 37.50% |

### Human Reviewer 1 vs AI Assessment 2

| Dimension | Value | Agree | Disagree | N | Agreement |
|---|---|---:|---:|---:|---:|
| criterion | PM-C1 | 11 | 14 | 25 | 44.00% |
| criterion | PM-C2 | 15 | 10 | 25 | 60.00% |
| criterion | PM-C3 | 20 | 5 | 25 | 80.00% |
| criterion | PM-C4 | 20 | 5 | 25 | 80.00% |
| criterion | PM-C5 | 23 | 2 | 25 | 92.00% |
| criterion | PM-C6 | 5 | 20 | 25 | 20.00% |
| criterion | PM-C7 | 12 | 13 | 25 | 48.00% |
| criterion | PM-C8 | 17 | 8 | 25 | 68.00% |
| condition | C01 | 16 | 8 | 24 | 66.67% |
| condition | C02 | 19 | 13 | 32 | 59.38% |
| condition | C03 | 16 | 8 | 24 | 66.67% |
| condition | C04 | 15 | 9 | 24 | 62.50% |
| condition | C05 | 15 | 9 | 24 | 62.50% |
| condition | C06 | 9 | 7 | 16 | 56.25% |
| condition | C07 | 18 | 6 | 24 | 75.00% |
| condition | C08 | 11 | 5 | 16 | 68.75% |
| condition | C10 | 4 | 12 | 16 | 25.00% |
| candidate | PM01 | 6 | 2 | 8 | 75.00% |
| candidate | PM02 | 13 | 3 | 16 | 81.25% |
| candidate | PM03 | 36 | 36 | 72 | 50.00% |
| candidate | PM04 | 37 | 27 | 64 | 57.81% |
| candidate | PM05 | 18 | 6 | 24 | 75.00% |
| candidate | PM06 | 13 | 3 | 16 | 81.25% |

### Human Reviewer 2 vs AI Assessment 1

| Dimension | Value | Agree | Disagree | N | Agreement |
|---|---|---:|---:|---:|---:|
| criterion | PM-C1 | 7 | 18 | 25 | 28.00% |
| criterion | PM-C2 | 6 | 19 | 25 | 24.00% |
| criterion | PM-C3 | 20 | 5 | 25 | 80.00% |
| criterion | PM-C4 | 22 | 3 | 25 | 88.00% |
| criterion | PM-C5 | 23 | 2 | 25 | 92.00% |
| criterion | PM-C6 | 4 | 21 | 25 | 16.00% |
| criterion | PM-C7 | 11 | 14 | 25 | 44.00% |
| criterion | PM-C8 | 0 | 25 | 25 | 0.00% |
| condition | C01 | 14 | 10 | 24 | 58.33% |
| condition | C02 | 11 | 21 | 32 | 34.38% |
| condition | C03 | 12 | 12 | 24 | 50.00% |
| condition | C04 | 12 | 12 | 24 | 50.00% |
| condition | C05 | 12 | 12 | 24 | 50.00% |
| condition | C06 | 7 | 9 | 16 | 43.75% |
| condition | C07 | 11 | 13 | 24 | 45.83% |
| condition | C08 | 7 | 9 | 16 | 43.75% |
| condition | C10 | 7 | 9 | 16 | 43.75% |
| candidate | PM01 | 5 | 3 | 8 | 62.50% |
| candidate | PM02 | 13 | 3 | 16 | 81.25% |
| candidate | PM03 | 29 | 43 | 72 | 40.28% |
| candidate | PM04 | 30 | 34 | 64 | 46.88% |
| candidate | PM05 | 10 | 14 | 24 | 41.67% |
| candidate | PM06 | 6 | 10 | 16 | 37.50% |

### Human Reviewer 2 vs AI Assessment 2

| Dimension | Value | Agree | Disagree | N | Agreement |
|---|---|---:|---:|---:|---:|
| criterion | PM-C1 | 11 | 14 | 25 | 44.00% |
| criterion | PM-C2 | 15 | 10 | 25 | 60.00% |
| criterion | PM-C3 | 20 | 5 | 25 | 80.00% |
| criterion | PM-C4 | 20 | 5 | 25 | 80.00% |
| criterion | PM-C5 | 23 | 2 | 25 | 92.00% |
| criterion | PM-C6 | 5 | 20 | 25 | 20.00% |
| criterion | PM-C7 | 12 | 13 | 25 | 48.00% |
| criterion | PM-C8 | 17 | 8 | 25 | 68.00% |
| condition | C01 | 16 | 8 | 24 | 66.67% |
| condition | C02 | 19 | 13 | 32 | 59.38% |
| condition | C03 | 16 | 8 | 24 | 66.67% |
| condition | C04 | 15 | 9 | 24 | 62.50% |
| condition | C05 | 15 | 9 | 24 | 62.50% |
| condition | C06 | 9 | 7 | 16 | 56.25% |
| condition | C07 | 18 | 6 | 24 | 75.00% |
| condition | C08 | 11 | 5 | 16 | 68.75% |
| condition | C10 | 4 | 12 | 16 | 25.00% |
| candidate | PM01 | 6 | 2 | 8 | 75.00% |
| candidate | PM02 | 13 | 3 | 16 | 81.25% |
| candidate | PM03 | 36 | 36 | 72 | 50.00% |
| candidate | PM04 | 37 | 27 | 64 | 57.81% |
| candidate | PM05 | 18 | 6 | 24 | 75.00% |
| candidate | PM06 | 13 | 3 | 16 | 81.25% |

### AI Assessment 1 vs AI Assessment 2

| Dimension | Value | Agree | Disagree | N | Agreement |
|---|---|---:|---:|---:|---:|
| criterion | PM-C1 | 21 | 4 | 25 | 84.00% |
| criterion | PM-C2 | 16 | 9 | 25 | 64.00% |
| criterion | PM-C3 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C4 | 23 | 2 | 25 | 92.00% |
| criterion | PM-C5 | 25 | 0 | 25 | 100.00% |
| criterion | PM-C6 | 21 | 4 | 25 | 84.00% |
| criterion | PM-C7 | 24 | 1 | 25 | 96.00% |
| criterion | PM-C8 | 8 | 17 | 25 | 32.00% |
| condition | C01 | 22 | 2 | 24 | 91.67% |
| condition | C02 | 24 | 8 | 32 | 75.00% |
| condition | C03 | 20 | 4 | 24 | 83.33% |
| condition | C04 | 21 | 3 | 24 | 87.50% |
| condition | C05 | 21 | 3 | 24 | 87.50% |
| condition | C06 | 14 | 2 | 16 | 87.50% |
| condition | C07 | 17 | 7 | 24 | 70.83% |
| condition | C08 | 12 | 4 | 16 | 75.00% |
| condition | C10 | 12 | 4 | 16 | 75.00% |
| candidate | PM01 | 7 | 1 | 8 | 87.50% |
| candidate | PM02 | 16 | 0 | 16 | 100.00% |
| candidate | PM03 | 62 | 10 | 72 | 86.11% |
| candidate | PM04 | 53 | 11 | 64 | 82.81% |
| candidate | PM05 | 16 | 8 | 24 | 66.67% |
| candidate | PM06 | 9 | 7 | 16 | 56.25% |
