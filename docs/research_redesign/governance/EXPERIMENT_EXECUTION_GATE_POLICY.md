# Experiment Execution Gate Policy

## Policy

Execution is denied unless every blocking requirement below is documented and verified. An engineering test, design validator, prompt file, or passing manifest is insufficient.

## Required gates

1. Phase 5 closure is documented and bound to accepted artifact hashes.
2. Phase 6 approved ground-truth requirements are satisfied where required by the approved design.
3. PM-C4 sufficiency and score-band approvals are documented.
4. PM-C8 sufficiency and score-band approvals are documented.
5. Prompt and rubric versions are frozen and hashed.
6. Provider, model, temperature and SDK details are pinned.
7. Reproducibility requirements are verified.
8. Independent reviewers are available and approved.
9. Preregistration of randomization, repeats, success metrics and missing-data handling is complete.
10. Explicit research-lead authorization exists and is bound to the exact configuration and prerequisites.
11. Phase 7 authorization is explicit and auditable.

## Fail-closed behavior

The machine-readable gate returns `false` if any `blocking=true` gate is not `APPROVED`, if required evidence references are absent, if hashes are stale, or if authorization evidence is invalid.

## Not an authorization mechanism

The existing `check_phase7_readiness.py` command only reports engineering/configuration readiness. Passing it does not set or imply authorization.
