# Sample Size and Limitations

## Existing dataset

The existing PM benchmark contains:

- 6 candidates;
- 10 conditions;
- 60 candidate-condition individual-assessment units;
- 6 tournament permutations;
- C01-C10 source transformations.

The benchmark can support a descriptive paired comparison of the control and treatment rubrics across 60 candidate-condition units.

## What can be measured

It can estimate paired differences in:

- PM-C4 and PM-C8 raw scores;
- evidence status;
- evidence-reference validity;
- unsupported-inference categories;
- cross-criterion contamination;
- recommendation stability;
- within-model repeated-run stability.

With independent human reviewers, it can also compare source support, but that remains a 60-unit human evaluation rather than a population estimate.

## What cannot be measured

- independent population-level reliability of PM hiring judgments;
- real-candidate generalizability;
- reviewer agreement with independent human reviewers unless genuinely independent reviewers are recruited;
- causal superiority of the rubric without preapproved, blinded, adequately powered evaluation;
- whether repeated model calls measure separate candidate samples.

## Repeated runs

Repeated runs are useful for within-model stability and prompt sensitivity. They are not independent candidate observations. The design should use repeated runs as clustered observations and report the clustering explicitly.

## Statistical limitations

The three synthetic benchmark pairs use controlled matched candidates, but only six candidates. Confidence intervals must account for candidate-level clustering. Effect estimates should not be described as population estimates.

No numerical power calculation is claimed because the treatment effect, intraclass correlation, and human adjudication sample are unobserved. A power analysis should be performed after preregistration of the target metric and approval of a minimum clinically/research-relevant difference.

## Additional data

For stronger evidence, add:

- independent, non-synthetic candidate evidence;
- more than six candidate profiles;
- preapproved ambiguous and high-confidence boundary cases;
- independent reviewers not connected to the previous passes;
- repeated runs at the model and candidate-condition level;
- a preregistered human support outcome;
- enough boundary strata to estimate PM-C4 and PM-C8 effects separately.
