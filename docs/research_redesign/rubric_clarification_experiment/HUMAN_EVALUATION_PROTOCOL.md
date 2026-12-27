# Human Evaluation Protocol

## Independence and blinding

- Recruit reviewers who were not H1, H2, or H3 in the previous three-pass variability study;
- use at least two independent reviewers for adjudication;
- conceal arm identity and rubric arm labels;
- conceal any output's control/treatment provenance;
- randomize output presentation order;
- do not show model rationale as human ground truth;
- disclose that the source evidence is synthetic benchmark evidence.

## Review units

Review both PM-C4 and PM-C8 for every completed candidate-condition arm. Include the cited evidence, transformed candidate profile, rationale, raw score, evidence status, and human source-support fields.

## Required judgments

For every reviewed criterion, record:

- evidence ID presence;
- candidate attribution;
- criterion relevance;
- rationale fidelity;
- unsupported causal, quantitative, ownership, or outcome claims;
- uncertainty/limitation representation;
- conclusion strength;
- overall source-support label.

Allowed overall labels are `JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, and `UNABLE_TO_ASSESS`.

## Evidence-verification sequence

1. verify that every citation resolves to the transformed profile;
2. verify that the evidence belongs to the candidate;
3. verify that the evidence is mapped to the criterion;
4. assess whether the rationale remains within the cited evidence;
5. identify unsupported additions and conclusion strength;
6. apply the approved rubric only after it is frozen and documented.

## Adjudication

- reviewers complete blinded units independently;
- disagreements are discussed only after independent entries are saved;
- an adjudicator may resolve disagreement or preserve disagreement as an uncertainty result;
- adjudication must not silently rewrite independent entries;
- reviewer identity and timestamps remain separate from the analysis output.

## Ambiguous cases

- use `INSUFFICIENT_CONTEXT` when source ambiguity prevents a judgment;
- use `UNABLE_TO_ASSESS` only when required source or output content is unavailable;
- do not infer real-world employers, schools, outcomes, or ownership;
- do not treat the model's evidence status as proof;
- do not score against a hidden human ground truth.
