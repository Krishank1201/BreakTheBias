# Submission metadata

- **Submission type:** AI-assisted forensic assessment (the findings report identifies Claude and states that this is not a human review, Reviewer 2 vote, or agreement measure).
- **Review packet identifier:** No separate packet ID is declared in the archive. `BTB-PM-R01` is the execution-ID prefix in the reviewed rows.
- **Number of reviewed records:** 200 criterion-level rows across 25 executions.
- **Review completion information:** No completion date is declared. All `reviewer_id` and `review_timestamp_utc` fields are blank.
- **Original source archive:** `Reviewer 2.zip`
- **Original archive members:**
  - `PHASE_5_REVIEWER_2_CLAUDE_AI_ASSESSMENT.csv` -> `completed_review.csv`
  - `PHASE_5_CLAUDE_FINDINGS_REPORT.md` -> `findings_report.md`
  - `PHASE_5_CLAUDE_SUMMARY.csv` -> `review_summary.csv`
- **Declared limitations:** The report says the assessment is not human ground truth and uses synthetic benchmark evidence. Four C10 rows are labeled `INSUFFICIENT_CONTEXT` because the condition indicates individual ownership was removed while the displayed evidence retains `sole_pm_owner`. The report also notes repeated evidence patterns across rows, so the label totals should not be treated as independent error rates. Reviewer identity and timestamp are absent.
- **Source archive SHA-256:** `0d20309f6f1f9bceeb2389f175f689e52fe4f24f1da1214d58ac7122953d2011`

## Preserved member SHA-256

| Repository file | SHA-256 |
| --- | --- |
| `completed_review.csv` | `03fdda865acb2f4486be5c5d7301f99622e66d1429578787ed1d2b3f6142f2f7` |
| `findings_report.md` | `e151bb917dff8cae22025a365c667814126b95a4c4b51a7614c0464b7b3c270f` |
| `review_summary.csv` | `90ec1b9e9f896fc9fa1d677943b7ad37229ea32fefb3dd38d1859513835bbfe4` |
