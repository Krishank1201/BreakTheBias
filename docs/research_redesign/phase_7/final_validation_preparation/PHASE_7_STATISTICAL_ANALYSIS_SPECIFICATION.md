# Phase 7 Statistical Analysis Specification

Implemented in `experiments/final_validation/stats.py` (stdlib Python, deterministic, tested on synthetic fixtures only — **no empirical p-values generated**):

1. **Wilcoxon signed-rank (`wilcoxon_signed_rank`)**: Paired continuous score deltas (`0–20`), zero-differences dropped, tie-corrected variance, two-sided normal approximation via `math.erfc`. Guards `n_nonzero < 6` → `INSUFFICIENT_DATA`.
2. **McNemar's exact (`mcnemar_exact`)**: Exact two-sided binomial test on discordant counts `(b, c)`. Guards `b + c == 0` → `INSUFFICIENT_DATA`.
3. **Clustered bootstrap CI (`clustered_bootstrap_ci`)**: Deterministic seeded (`seed=42`) cluster-level resampling respecting within-candidate/pair correlation. Guards `< 2` non-empty clusters → `INSUFFICIENT_DATA`.
4. **Holm–Bonferroni (`holm_bonferroni`)**: Step-down family-wise error control preserving `None` entries for underpowered tests.

*Missing data & failed API runs*: Never imputed silently; report both intent-to-treat and complete-case denominators.
