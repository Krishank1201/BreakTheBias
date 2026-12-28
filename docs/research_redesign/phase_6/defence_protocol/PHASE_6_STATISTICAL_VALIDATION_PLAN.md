# Phase 6 Statistical Validation Plan

*No statistical significance is claimed prior to authorized execution.*

- **Experimental unit**: Matched `(candidate_id, condition_id, criterion_id)` triple evaluated across `A0B0`, `A1B0`, `A0B1`, `A1B1` in both single-turn stateless and multi-turn carry-over modes.
- **Repeated runs**: Minimum `k >= 3` independent runs per cell (same prompt, temperature `0.0` or fixed seed, full `prompt_text` + `runner_git_commit` + `model_id` + `provider` recorded) to separate stochastic variance from perturbation effects.
- **Paired comparisons & test selection**:
  - Continuous score deltas (`0–20` scale, small `n`, potentially non-normal): **Wilcoxon signed-rank test** on matched pairs (non-parametric, avoids normality assumption).
  - Binary flips / pass-fail outcomes (e.g., recommendation flip, `WRONG_CRITERION` error): **McNemar's exact test** on discordant paired outcomes.
  - Uncertainty intervals: **Clustered bootstrap 95% CIs** (resampling at candidate-pair level to respect within-candidate correlation).
- **Multiple comparisons**: **Holm–Bonferroni** family-wise error control across the 10 conditions and 8 criteria.
- **Missing/failed executions**: Retain all API errors transparently (no silent imputation); report both intent-to-treat (all planned) and complete-case denominators.
- **Practical significance**: Report absolute score deltas (≥ `2.0` points on `0–20` scale) and recommendation-flip counts alongside p-values.
