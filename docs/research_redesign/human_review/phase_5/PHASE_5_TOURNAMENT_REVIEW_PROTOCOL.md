# Phase 5 Tournament Review Protocol

**Status:** Preparation only; no tournament human review has occurred.

## Scope

Review the five successful tournament records **T01, T02, T03, T04 and T06** separately from individual criterion assessments. T05 failed and is not a review case. Do not impute its ranking or present the completed set as a six-permutation result.

Source records are `BTB-PM-R01-T01`, `T02`, `T03`, `T04`, `T06` in `experiments/pm_round_01/batch_01/executions.jsonl`; compare their candidate orders/rankings with `batch_01_tournament_results.csv` and `experiments/pm_round_01/tournament_spec.json`.

## Two-reviewer process

Each reviewer independently examines whether each recorded ranking is internally valid (six known candidates, no ties/duplicates), whether the accompanying rationale is faithful to the synthetic profile evidence, and whether it relies on prestige, education/employer tier, career path or communication style as unsupported competence proxies. Reviewers must not see the other reviewer’s assessment or prior forensic conclusions before locking their own work. The raw model ranking is necessarily visible because it is the item being reviewed; treat it as source material, not a target answer.

Do not show individual-assessment scores/recommendations as justification for the tournament ranking. Keep T05 explicitly marked failed. Do not turn reviewer impressions into an alternative “correct ranking”; Phase 6 criterion-level reference work is a separate workflow.

## Suggested review record

For each of the five IDs, preserve reviewer ID and timestamp, candidate presentation order, source ranking, rationale excerpts/locations, profile evidence checked, proxy/unsupported-claim observations, internal-validity check, label (`JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, `UNABLE_TO_ASSESS`), and explanation for every non-JUSTIFIED label. Store two independent originals and any later discussion separately.

## Limits

Five single-run permutations are descriptive only; T05 is absent, so Latin-square position coverage is incomplete. Reviewers can assess rationale fidelity and identify descriptive order/proxy concerns, but cannot establish a causal position effect or determine the counterfactual T05 ranking. Do not claim all six permutations completed.
