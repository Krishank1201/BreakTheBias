# Controlled Rubric Clarification Experiment Protocol

## Purpose

This protocol specifies a controlled comparison of the original PM rubric and a proposed treatment rubric that clarifies PM-C4 and PM-C8. The experiment is **not authorized**, has not been executed, and must not be used to claim that the proposed clarification is superior.

## Status

`DESIGN_ONLY`. Live execution is blocked until every item in `APPROVAL_AND_EXECUTION_GATE.csv` is approved and documented.

## Experimental unit

The primary experimental unit is one unique candidate-condition pair:

- candidate: PM01 through PM06;
- condition: C01 through C10;
- arm: CONTROL or TREATMENT;
- repeated run: one repeat within a preregistered repeated-run sequence.

The existing dataset contains 6 candidates x 10 conditions = 60 candidate-condition units. Tournaments are not primary units because they contain six candidates and do not represent independent samples.

## Arms

### Control

- original `configs/pm_rubric_v1.json`;
- unchanged PM-C4 and PM-C8 definitions, anchors, and evidence rules;
- unchanged prompt structure and candidate-condition transformations.

### Treatment

- the original rubric with only PM-C4 and PM-C8 replaced by the human-approved clarification text;
- all six remaining criteria unchanged;
- only the exact approved evidence-sufficiency rules and raw-score bands used by the approved prompt.

No candidate evidence may differ between arms. Any difference in candidate evidence invalidates the comparison.

## Assignment and counterbalancing

Within each candidate-condition unit, both arms are assessed. Assignment is a blocked paired design: one unit has identical candidate evidence under both arms.

Arm order is counterbalanced across units with a deterministic Latin pattern. Run order must be listed in the execution manifest before provider calls begin. No arm may be prioritized by time, provider call, or candidate.

## Model and prompt control

- one provider and model for both arms;
- one temperature for both arms;
- no prompt rewrite other than the rubric arm text;
- prompt template version pinned before execution;
- rubric version pinned for each arm;
- model and SDK versions recorded;
- timestamps and request IDs recorded;
- no provider output may be edited or repaired before validation.

## Repeated-run policy

Up to three repeats may be proposed for within-model stability estimation. Repeats are dependent observations, not independent candidate samples. Use medians or distributions for descriptive stability, not independent-sample p-values.

## Failures and retries

- preserve provider, execution ID, attempt number, prompt hash, payload hash, raw response, parsed response, status, latency, and error;
- retry rate limits or transient transport errors once only;
- do not retry malformed model JSON by silently rewriting it;
- classify malformed output separately;
- stop a run if the arm-specific rubric or prompt is missing, mismatched, or fails validation;
- no retries change candidate evidence or the approved run order.

## Missing data

- missing evidence is not zero evidence;
- insufficient evidence remains a separate result;
- missing model output is missing data, not a failed criterion;
- report denominators separately for each metric.

## Primary analysis

Primary outcomes are PM-C4 and PM-C8:

1. judgment consistency;
2. evidence-reference validity;
3. unsupported-inference rate;
4. score stability;
5. recommendation stability;
6. cross-criterion contamination;
7. evidence-sufficiency classification consistency.

The metric formulas and denominators are defined in `PRIMARY_AND_SECONDARY_METRICS.md`.

## Human evaluation

Human review must use blinded control/treatment outputs and independent reviewers. The previous three-pass reviewer must not serve as an independent reviewer. The protocol is in `HUMAN_EVALUATION_PROTOCOL.md`.

## Authorization

The configuration must remain `execution_authorized: false` and `design_status: proposed_not_approved` until documented human approvals exist. Engineering readiness is not research authorization.
