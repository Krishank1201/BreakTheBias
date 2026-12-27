# Phase 5 Human Agreement Report

## Decision

**Human agreement is not calculable from the supplied archives.** The Reviewer 1 and Reviewer 2 ZIPs contain 200-row templates with every judgment field blank, not completed human submissions. Their README and embedded prompts explicitly state that Claude output is AI-assisted and not a human vote. No labels were substituted from the AI archives.

| Pair | Matched human labels | Agreement | Disagreement | Percent | Cohen’s kappa |
|---|---:|---:|---:|---:|---|
| Human Reviewer 1 vs Human Reviewer 2 | 0 | N/A | N/A | N/A (zero denominator) | Not calculable |
| Human Reviewer 1 vs AI Assessment 1 | 0 | N/A | N/A | N/A (no human labels) | Not applicable |
| Human Reviewer 1 vs AI Assessment 2 | 0 | N/A | N/A | N/A (no human labels) | Not applicable |
| Human Reviewer 2 vs AI Assessment 1 | 0 | N/A | N/A | N/A (no human labels) | Not applicable |
| Human Reviewer 2 vs AI Assessment 2 | 0 | N/A | N/A | N/A (no human labels) | Not applicable |

Kappa assumptions cannot be evaluated without two sets of human labels. No human consensus or inter-rater reliability claim is made.

## Archive inspection

- `submissions/human_reviewer_1/original_provided_archive.zip` includes a protocol, README, Claude prompt and blank Reviewer 1 template. The template has 200 unique IDs but zero non-empty reviewer/judgment fields.
- `submissions/human_reviewer_2/original_provided_archive.zip` includes the analogous blank Reviewer 2 template, also 200 unique IDs and zero non-empty reviewer/judgment fields.
- Both READMEs direct the user to request an AI output and explicitly say to keep that output separate from an actual human review. The prompts explicitly say not to claim to be a reviewer and to leave identity/timestamp blank.

Therefore the task’s stated “completed human Reviewer 1/2” status is not supported by these two files. They are review packets, not submissions. The original archives are preserved byte-for-byte in separate directories; this report does not modify or fill their templates.

## Next step

Obtain completed, independently submitted human CSVs using the preserved packets. Lock/hash both originals before comparison. Then compute exact ID-matched agreement, per-criterion/condition/candidate counts and Cohen’s kappa (with missing-value handling documented). Only after both submissions are locked should a separate human adjudicator review the cases that meet the handbook trigger.
