# Reviewer 4 Reconciliation Package

This versioned package adds the separately submitted Reviewer 4 stream to the H1/H2/H3 within-person review passes.

## Contents

- `REVIEWER_4_SUBMISSION_VALIDATION_REPORT.md`
- `REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md`
- `FOUR_REVIEWER_AGREEMENT_REPORT.md`
- `FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv`
- `FOUR_REVIEWER_DISAGREEMENT_REGISTER.csv`
- `CRITERION_LEVEL_AGREEMENT_ANALYSIS.csv`
- `CONDITION_LEVEL_AGREEMENT_ANALYSIS.csv`
- `CANDIDATE_LEVEL_AGREEMENT_ANALYSIS.csv`
- `REVIEWER_4_RECONCILIATION_MANIFEST.json`

## Reproduce

```powershell
python scripts/build_reviewer4_reconciliation.py
python scripts/validate_phase5_reviewer4_submission.py docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv
python -m pytest -q tests/test_reviewer4_reconciliation.py
```

The package does not adjudicate disagreements, quarantine records, change historical outputs or authorize live research execution.

Phase 5 remains OPEN. Phase 6 remains PREPARATION_ONLY. Phase 7 remains UNAUTHORIZED and `execution_authorized=false`.
