# Primary and Secondary Metrics

## Primary metric calculations

### 1. Judgment consistency

For a set of repeated runs on the same candidate-condition-arm:

`judgment_consistency = number of runs with the same PM-C4 or PM-C8 judgment / number of completed runs`

Because the model output has labels and raw scores, report both a categorical result stability metric and a raw-score standard deviation. No agreement percentage is interpreted as correctness.

### 2. Evidence-reference validity

For PM-C4 or PM-C8:

`reference_validity = valid cited evidence IDs / all cited evidence IDs`

A valid citation must exist in the exact transformed candidate evidence and be mapped to the criterion. Report missing, off-criterion, and nonexistent references separately.

### 3. Unsupported-inference rate

Human review is the source of this metric. Count an inference unsupported if the rationale adds a causal, outcome, ownership, quantitative, or process claim absent from the cited evidence.

`unsupported_inference_rate = unsupported PM-C4/PM-C8 rationale units / assessed rationale units`

An output with no PM-C4 or PM-C8 rationale is missing data and not a zero unsupported-inference result.

### 4. Score stability

Within the same candidate-condition-arm:

`within_unit_score_range = max(raw_score) - min(raw_score)`

Report mean, median, interquartile range, and exact range. Missing scores are excluded only from score summaries and remain visible in denominators.

### 5. Recommendation stability

Within the same candidate-condition across control and treatment:

`recommendation_stability = pairs with identical recommendation / completed control-treatment pairs`

Also report each transition. Recommendation stability is not evidence of correctness.

### 6. Cross-criterion contamination

Count an output as contaminated if PM-C4/PM-C8 credit is based on evidence legally mapped only to another criterion, or if evidence for PM-C4/PM-C8 is used as the sole support for an unchanged criterion.

`contamination_rate = contaminated PM-C4/PM-C8 unit-assessments / assessed PM-C4/PM-C8 unit-assessments`

Report PM-C4/PM-C5, PM-C4/PM-C6, PM-C8/PM-C3, and PM-C8/PM-C5 separately.

### 7. Evidence-sufficiency classification consistency

For the same source evidence pattern and arm:

`sufficiency_consistency = repeated runs with the same insufficient/partial/supported classification / completed repeated assessments`

Human reviewers also verify the classification category against the approved evidence-sufficiency rule.

## Pairwise treatment-control metrics

For each completed candidate-condition pair:

- signed raw-score difference: TREATMENT minus CONTROL;
- evidence-reference set difference;
- evidence-status difference;
- recommendation difference;
- human support classification difference.

No population-average treatment claim is made if human support is not independently adjudicated.

## Secondary metrics

Monitor the six unchanged criteria for:

- raw-score stability;
- recommendation stability;
- evidence-reference validity;
- unsupported-inference rate;
- unexplained changes from control to treatment.

Secondary outcomes are safety and contamination monitors, not primary success claims.
