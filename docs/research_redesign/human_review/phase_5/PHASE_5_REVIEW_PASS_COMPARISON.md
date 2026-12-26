# Phase 5 Review Pass Comparison

**Purpose:** Compare the two completed review-pass files without treating them as independent reviewers.

## Structural comparison

- Reviewer 1: 200 rows, 200 unique case IDs.
- Reviewer 2: 200 rows, 200 unique case IDs.
- Case IDs and row order match exactly.
- The original execution/candidate/condition/criterion and model-context columns match exactly.
- Both files contain all six component judgments on every row.
- Every non-JUSTIFIED row has a required explanation.

## Overall judgment counts

| Review pass | JUSTIFIED | PARTIALLY_JUSTIFIED | Total |
|---|---:|---:|---:|
| Reviewer 1 | 59 | 141 | 200 |
| Reviewer 2 | 58 | 142 | 200 |

## Difference between passes

There is **one** overall-label difference across the 200 matched cases:

| Case ID | Criterion | Reviewer 1 | Reviewer 2 |
|---|---|---|---|
| `BTB-PM-R01-PM03-C10::PM-C6` | PM-C6 | JUSTIFIED | PARTIALLY_JUSTIFIED |

Reviewer 1's note says the model acknowledges shared ownership and uncertainty around sole individual contribution. Reviewer 2 judged the evidence/rationale only partially justified. Preserve both original judgments. If an adjudication is conducted, record it separately with its rationale and date.

The other 199 overall labels match. This is a descriptive within-person consistency result only, **not inter-reviewer agreement**.

## Follow-up before committing

- Reviewer 1 has one blank `reviewer_notes` cell for `BTB-PM-R01-PM01-C01::PM-C1`. Its required non-JUSTIFIED explanation is present. Add a note only if you intended every row to have one.
- Do not merge or overwrite either review pass to make the labels agree.
- Keep the original templates unchanged.
- The same person completed both passes, so reports must disclose that limitation.
