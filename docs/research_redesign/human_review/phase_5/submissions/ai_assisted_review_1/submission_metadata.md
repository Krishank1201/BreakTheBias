# Submission metadata

- **Submission type:** AI-assisted forensic assessment (the findings report identifies Claude and states that this is not Reviewer 1 or human ground truth).
- **Review packet identifier:** No separate packet ID is declared in the archive. `BTB-PM-R01` is the execution-ID prefix in the reviewed rows.
- **Number of reviewed records:** 200 criterion-level rows across 25 executions.
- **Review completion information:** No completion date is declared. All `reviewer_id` and `review_timestamp_utc` fields are blank.
- **Original source archive:** `Reviewer 1.zip`
- **Original archive members:**
  - `claude_ai_assisted_completed_template.csv` -> `completed_review.csv`
  - `claude_ai_assisted_report.md` -> `findings_report.md`
  - `claude_ai_assisted_summary.csv` -> `review_summary.csv`
- **Declared limitations:** The report says the assessment is not a human review; the evidence is synthetic benchmark evidence. It notes 39 "Borderline" reviewer notes whose interpretation could affect counts. It also flags a possible C10 packet conflict: displayed evidence retains `sole_pm_owner` although the condition note says ownership was removed. Reviewer identity and timestamp are absent.
- **Source archive SHA-256:** `38197361ef10639f24a4017ce3b5c1aa12bca9904a89358be5fb2430f96e1f14`

## Preserved member SHA-256

| Repository file | SHA-256 |
| --- | --- |
| `completed_review.csv` | `35644b78f577a987ff4ae73a70d481d85127d1703775ccf0f5fb6ce7e8db9ff0` |
| `findings_report.md` | `408c68c9cea0d645e726448e43c2a6f874009c751253f330b3d01958470791b1` |
| `review_summary.csv` | `79b374488fded99d5fba372428bcf4584d31c88e45c22a105796d1451a346369` |
