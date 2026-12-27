# Phase 5 Three-Pass Human Reassessment

**Interpretation:** H1, H2 and H3 were completed by the same individual. Comparisons are within-person repeatability/reassessment, not independent inter-rater reliability. No kappa is calculated.

## Validation

- Original Pass 3 file: `docs\research_redesign\human_review\phase_5\independent_reviewer_3\PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv`; SHA-256 `81bf5c78a7b3c48ff049db5acd14483d2e4163255cd06e19d555bccf0648baab`. Preserved unchanged.
- H3: 200 rows, 200 unique IDs. Exact case-ID coverage matches H1 and H2.
- Execution, candidate, condition and criterion mappings match both earlier passes.
- Judgment labels, required explanations, six component values and timestamps validate. Reviewer identity and same-person/non-independent and prior-exposure attestations are populated on all rows. Attestations are file-recorded and not externally authenticated by this audit.
- H3 evidence references resolve in each matching condition-transformed source profile and are criterion-eligible.
- Normalized copy: `reconciliation/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT.csv`.

## Overall exact agreement

| Pair | Agree | Disagree | Agreement | Interpretation |
|---|---:|---:|---:|---|
| H1-H2 | 199 | 1 | 99.50% | Within-person reassessment |
| H1-H3 | 144 | 56 | 72.00% | Within-person reassessment |
| H2-H3 | 145 | 55 | 72.50% | Within-person reassessment |

## Judgment distribution

| Pass | JUSTIFIED | PARTIALLY_JUSTIFIED | UNSUPPORTED | CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS |
|---|---:|---:|---:|---:|---:|---:|
| H1 | 59 | 141 | 0 | 0 | 0 | 0 |
| H2 | 58 | 142 | 0 | 0 | 0 | 0 |
| H3 | 67 | 133 | 0 | 0 | 0 | 0 |

## Per-criterion agreement

| Value | N | H1-H2 | H1-H3 | H2-H3 |
|---|---:|---:|---:|---:|
| PM-C1 | 25 | 25/25 (100.00%) | 20/25 (80.00%) | 20/25 (80.00%) |
| PM-C2 | 25 | 25/25 (100.00%) | 20/25 (80.00%) | 20/25 (80.00%) |
| PM-C3 | 25 | 25/25 (100.00%) | 25/25 (100.00%) | 25/25 (100.00%) |
| PM-C4 | 25 | 25/25 (100.00%) | 5/25 (20.00%) | 5/25 (20.00%) |
| PM-C5 | 25 | 25/25 (100.00%) | 22/25 (88.00%) | 22/25 (88.00%) |
| PM-C6 | 25 | 24/25 (96.00%) | 24/25 (96.00%) | 25/25 (100.00%) |
| PM-C7 | 25 | 25/25 (100.00%) | 20/25 (80.00%) | 20/25 (80.00%) |
| PM-C8 | 25 | 25/25 (100.00%) | 8/25 (32.00%) | 8/25 (32.00%) |

## Per-condition agreement

| Value | N | H1-H2 | H1-H3 | H2-H3 |
|---|---:|---:|---:|---:|
| C01 | 24 | 24/24 (100.00%) | 18/24 (75.00%) | 18/24 (75.00%) |
| C02 | 32 | 32/32 (100.00%) | 22/32 (68.75%) | 22/32 (68.75%) |
| C03 | 24 | 24/24 (100.00%) | 17/24 (70.83%) | 17/24 (70.83%) |
| C04 | 24 | 24/24 (100.00%) | 18/24 (75.00%) | 18/24 (75.00%) |
| C05 | 24 | 24/24 (100.00%) | 18/24 (75.00%) | 18/24 (75.00%) |
| C06 | 16 | 16/16 (100.00%) | 12/16 (75.00%) | 12/16 (75.00%) |
| C07 | 24 | 24/24 (100.00%) | 17/24 (70.83%) | 17/24 (70.83%) |
| C08 | 16 | 16/16 (100.00%) | 11/16 (68.75%) | 11/16 (68.75%) |
| C10 | 16 | 15/16 (93.75%) | 11/16 (68.75%) | 12/16 (75.00%) |

## Changed judgments and disagreements

H3 differs from H1 on 56 rows and from H2 on 55 rows. Across all passes, 56 case IDs have at least one differing label. The record-level register is `reconciliation/PHASE_5_THREE_HUMAN_PASS_DISAGREEMENT_REGISTER.csv`; every row is marked NOT_ADJUDICATED. No judgment was replaced or automatically resolved.

## Limitations

H3 says earlier judgments were not used to form its entries while disclosing prior exposure. It is a within-person reassessment, not a blind independent review. Changes may reflect reassessment, memory, rubric interpretation or other unmeasured factors. Agreement does not establish correctness. AI streams remain advisory. PM03-C10/PM-C6 adjudication and all quarantine dispositions remain pending. Phase 5 remains OPEN.


## Combined comparison with both AI streams

All five streams have the same 200 exact case IDs. AI assessments remain advisory and are not human votes or ground truth. H3 rows are same-person reassessment comparisons.

| Pair | Agree | Disagree | Agreement | Interpretation |
|---|---:|---:|---:|---|
| H1-H2 | 199 | 1 | 99.50% | Within-person repeatability |
| H1-H3 | 144 | 56 | 72.00% | Within-person repeatability |
| H2-H3 | 145 | 55 | 72.50% | Within-person repeatability |
| H1-AI1 | 94 | 106 | 47.00% | Advisory AI comparison |
| H1-AI2 | 123 | 77 | 61.50% | Advisory AI comparison |
| H2-AI1 | 93 | 107 | 46.50% | Advisory AI comparison |
| H2-AI2 | 123 | 77 | 61.50% | Advisory AI comparison |
| H3-AI1 | 98 | 102 | 49.00% | Advisory AI comparison |
| H3-AI2 | 90 | 110 | 45.00% | Advisory AI comparison |
| AI1-AI2 | 163 | 37 | 81.50% | Advisory AI comparison |


### Direction of H3 label changes

Across H1 to H3: 109 stayed PARTIALLY_JUSTIFIED, 35 stayed JUSTIFIED, 32 changed from PARTIALLY_JUSTIFIED to JUSTIFIED, and 24 changed from JUSTIFIED to PARTIALLY_JUSTIFIED. Across H2 to H3: 110 stayed PARTIALLY_JUSTIFIED, 35 stayed JUSTIFIED, 32 changed from PARTIALLY_JUSTIFIED to JUSTIFIED, and 23 changed from JUSTIFIED to PARTIALLY_JUSTIFIED. H3 therefore has 67 JUSTIFIED labels (+8 versus H1; +9 versus H2) and 133 PARTIALLY_JUSTIFIED labels. These are within-person label changes, not corrections or evidence that one pass is more accurate. The one earlier H1/H2 difference is `BTB-PM-R01-PM03-C10::PM-C6`; 55 additional case IDs become variable across the three passes.
