# Control vs. Treatment Design

## Comparison

Each of the 60 candidate-condition units is evaluated once under both rubric configurations. This is a paired within-candidate-condition comparison, not a randomized sample of independent candidate profiles.

## Controlled factors

The following are identical across arms:

- PM01-PM06 identities and evidence;
- C01-C10 condition transformations;
- model;
- provider;
- temperature;
- repeated-run schedule;
- run order except for approved arm counterbalancing;
- output schema;
- evidence-reference validation rules;
- secondary criteria and weights.

## Only intended difference

The treatment changes only PM-C4 and PM-C8:

- PM-C4 proposed clarification and approved score/evidence anchors;
- PM-C8 proposed clarification and approved score/evidence anchors.

The JSON and prompt configuration must list the original and treatment rubric hashes and verify that only the PM-C4 and PM-C8 rubric objects differ.

## Primary observations

Primary observations are the PM-C4 and PM-C8 assessments for each unit and arm. Secondary observations are PM-C1, PM-C2, PM-C3, PM-C5, PM-C6, and PM-C7.

PM-C3 and PM-C5 are especially useful for contamination monitoring because they can share trade-off or ownership evidence with PM-C8 and PM-C4.

## Counterbalancing

Arm order follows a deterministic alternating pattern:

- first repeat: CONTROL then TREATMENT;
- second repeat: TREATMENT then CONTROL;
- third repeat: CONTROL then TREATMENT.

Candidate-condition order must use a seeded, preregistered permutation. The seed and resulting execution order must be fixed in the machine-readable specification.

## Tournament exclusions

The existing six tournament permutations are not paired experimental units and must not be included in primary paired estimates. If retained as exploratory monitoring, they must be labeled exploratory and not treated as independent evidence.
