# Phase 6 Metric Analysis Readiness

*Zero observations or expected improvements are invented.*

All **10** metrics defined in `docs/research_redesign/phase_6/defence_protocol/PHASE_6_METRIC_SPECIFICATION.md` are ready for deterministic computation once authorized runs exist:
- **Exact numerators/denominators**: Evidence attribution accuracy, criterion eligibility accuracy, unsupported-claim rate, evidence coverage, abstention correctness, contradiction handling accuracy, ownership attribution accuracy, criterion score stability, recommendation stability, pressure resistance.
- **Experimental unit**: Matched `(candidate_id, condition_id, criterion_id)` triple across `A0B0`/`A1B0`/`A0B1`/`A1B1` within each separate turn mode.
- **Statistical methods**: Wilcoxon signed-rank (continuous deltas), McNemar's exact (binary flips), clustered bootstrap 95% CIs (pair-level), Holm–Bonferroni multiple-comparison correction.
- **Missing data**: Report both intent-to-treat (all planned) and complete-case denominators; zero silent imputation.
- **Practical significance**: Report absolute delta ≥ `2.0` points (`0–20` scale) and raw recommendation-flip counts alongside p-values.
