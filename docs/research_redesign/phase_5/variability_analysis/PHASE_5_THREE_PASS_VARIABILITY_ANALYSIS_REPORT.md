# Phase 5 Three-Pass Within-Person Judgment Variability Analysis

## Executive summary

All three passes were completed by the same individual. H3 is explicitly a within-person reassessment. The analysis measures pass-to-pass judgment variability and is not independent inter-rater reliability, ground truth, or evidence that a later pass is more accurate.

Validated population: 200 exact criterion-level record IDs in each pass. 56 records (28.00%) vary across at least one pass; 144 (72.00%) are stable across all three. 55 records have H1=H2 and H3 differs; the original H1/H2 difference set has 1 record(s).

## Data validation

H1/H2/H3 each have 200 unique matching IDs; no missing or duplicate IDs. Labels are in the protocol vocabulary; component values, reviewer IDs, attestations, timestamps and evidence references were checked. H3 has a valid non-JUSTIFIED explanation on every such row. H3 evidence references resolve in the matching condition-transformed source packet and map to the reviewed criterion. Input file hashes are recorded in the manifest. The H3 source packet path used is `docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv`; the similarly named path under `docs/research_redesign/phase_5/independent_reviewer_3/` does not exist.

The reviewer attestations are present as file contents but not externally authenticated by this repository analysis. H3 discloses prior exposure while stating prior judgments were not used to form the proposed entries.

## Overall transition analysis

| Pair | Agreement | Changed | Agreement percent |
|---|---:|---:|---:|
| H1-H2 | 199/200 | 1/200 | 99.50% |
| H1-H3 | 144/200 | 56/200 | 72.00% |
| H2-H3 | 145/200 | 55/200 | 72.50% |

Three-pass label distribution:

| Pass | JUSTIFIED | PARTIALLY_JUSTIFIED | UNSUPPORTED | CONTRADICTED_BY_SOURCE | INSUFFICIENT_CONTEXT | UNABLE_TO_ASSESS |
|---|---:|---:|---:|---:|---:|---:|
| H1 | 59 | 141 | 0 | 0 | 0 | 0 |
| H2 | 58 | 142 | 0 | 0 | 0 | 0 |
| H3 | 67 | 133 | 0 | 0 | 0 | 0 |

Records where H1=H2 but H3 differs: 55. This is the exact set relation behind the 55 newly variable records. Records with three distinct labels: 0 (the observed data use only two labels, JUSTIFIED and PARTIALLY_JUSTIFIED).

Full 6×6 transition matrices, including zero-count valid-label transitions, are in `THREE_PASS_TRANSITION_SUMMARY.csv`.

### Directional changes

- H1-H2: PARTIALLY_JUSTIFIED → JUSTIFIED 0; JUSTIFIED → PARTIALLY_JUSTIFIED 1; all other valid-label transitions are 0.
- H1-H3: PARTIALLY_JUSTIFIED → JUSTIFIED 32; JUSTIFIED → PARTIALLY_JUSTIFIED 24; all other valid-label transitions are 0.
- H2-H3: PARTIALLY_JUSTIFIED → JUSTIFIED 32; JUSTIFIED → PARTIALLY_JUSTIFIED 23; all other valid-label transitions are 0.

H3 has 67 JUSTIFIED labels versus 59 in H1 and 58 in H2. This is an aggregate shift toward JUSTIFIED labels relative to both earlier passes, with changes in both directions. It does not establish a psychological mechanism or that H3 is more accurate.

## Criterion-level results

Most variable criteria by any-change rate: PM-C4 (20/25, 80.00%). Least variable: PM-C3 (0/25). See `CRITERION_VARIABILITY_ANALYSIS.csv` for all distributions, agreements, H3-differs-from-both counts and directional transitions.

## Condition-level results

Most variable conditions by any-change rate: C02 (10/32, 31.25%), C08 (5/16, 31.25%), C10 (5/16, 31.25%). Least variable: C01 (6/24, 25.00%), C04 (6/24, 25.00%), C05 (6/24, 25.00%), C06 (4/16, 25.00%). C08 and C10 results are descriptive; condition is not inferred to cause review variability. C09 has no eligible review rows.

## Candidate-level results

The highest candidate-group variability rate is PM05 (9/24, 37.50%), PM06 (6/16, 37.50%). These describe which record groupings had more pass changes and are not candidate-quality conclusions.

## Evidence-pattern investigation

The pattern register groups each variable case into a source-checkable interpretation topic. These are descriptive categories, not predetermined failure types or causal explanations. Each row retains exact labels, reviewer explanations, H1/H2 model-cited IDs, H3 references, transformed-source descriptions and a limitation.

- `C10_SHARED_OWNERSHIP_AND_SUCCESS_MEASURE`: 1 variable record(s).
- `DELIVERED_SCOPE_AND_OWNERSHIP_DETAIL`: 3 variable record(s).
- `EXPERIMENT_OUTCOME_AND_MEASUREMENT_DETAIL`: 17 variable record(s).
- `OUTCOME_TARGET_VS_OBSERVED_RESULT`: 3 variable record(s).
- `PROBLEM_VALIDATION_AND_RESEARCH_SYNTHESIS`: 10 variable record(s).
- `RISK_ASSUMPTIONS_AND_MITIGATION_THRESHOLD`: 17 variable record(s).
- `STAKEHOLDER_COMMUNICATION_ARTIFACT_SPECIFICITY`: 5 variable record(s).

Several patterns are compatible with distinct thresholds rather than contradictory facts. For example, the source can state an intended retention target without establishing the target was reached; record a defined experiment and reported lift without specifying all measurement details; or document a rollback trigger without enumerating every assumption. H1/H2 sometimes judged these omissions material while H3 sometimes did not. H3’s JUSTIFIED rows generally have no row-specific explanation because the protocol does not require one, so support for the changed label cannot be evaluated from an H3 explanation in those cases. Source evidence can make an interpretation plausible but does not create an absent rationale.

## Focused cases

See `FOCUSED_CASE_EXAMINATION.md` for eight source-grounded cases, including the pending PM03-C10/PM-C6 difference, C08-context variation, and cases where H1=H2 but H3 differs. The PM03-C10/PM-C6 case is not adjudicated here. No consensus labels are assigned.

## Interpretations, limits and research implications

The results establish recorded variability across repeat passes by one person. They do not show why labels changed, whether fatigue, learning, memory, anchoring or bias occurred, or which label is correct. There are no three-distinct-label records because only two labels appear in the observed passes. The 99.5% H1/H2 agreement is within-person repeat consistency, not independent reviewer reliability. AI assessments remain advisory and are not used as ground truth.

For research interpretation, the changed records identify rubric boundaries worth clarifying before any later independent review: intended versus observed outcomes, evidence of experiment design versus measurement/execution, what constitutes enough uncertainty mitigation, and what artifact detail is required for stakeholder collaboration. Preserve the pass labels and explanations, adjudicate the pending case separately, and obtain a genuinely independent reviewer before making reliability claims.

Phase 5 remains OPEN. No adjudication, quarantine disposition, Phase 6 ground-truth work, or Phase 7 authorization is performed by this analysis.
