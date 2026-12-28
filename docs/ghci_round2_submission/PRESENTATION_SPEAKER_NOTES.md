# Presentation Speaker Notes (Slides 1–10)

1. **Slide 1 (Title)**: Introduce Break the Bias as a decision-integrity audit harness for LLM-assisted hiring/evaluation, aligned with GHCI Problem Statement 3.
2. **Slide 2 (Problem)**: Emphasize that the failure mode is *confident misattribution*—not just wrong answers, but answers backed by authority notes, style cues, or weak evidence.
3. **Slide 3 (Research Question)**: Read the question verbatim and explain why Product Manager evaluation is a strong synthetic domain (ambiguous ownership, mixed qualitative/quantitative signals).
4. **Slide 4 (Methodology)**: Walk through the 6 stages and highlight that we explicitly refuse to jump straight to "Validation" before "Reproduction" and "Defence".
5. **Slide 5 (Architecture)**: Highlight offline-first reproducibility, fail-closed execution gating, and `ProtectedArtifactGuard`.
6. **Slide 6 (Experimental Design)**: Briefly contrast invariant perturbations (`C02`–`C07`, `C09`–`C10`) with legitimate evidence (`C08`). Note `T01`–`T06` tournament permutations.
7. **Slide 7 (Evidence Validation)**: Walk through the Batch 1 funnel carefully—do not conflate 64 successes with 64 clean records; 34 remain quarantined with 101 evidence-reference issues.
8. **Slide 8 (Prototype & Demo)**: Point out the exact test counts (191 engineering+governance passed, 1 skipped; 32 governance passed) and clearly state the mock demo is **not** research evidence.
9. **Slide 9 (Limitations)**: Frame transparency as a scientific strength. Mention the 7 blocked historical provenance checks, same-person review passes, and 13 unexecuted stress tests.
10. **Slide 10 (Conclusion)**: Summarize the core takeaway—trustworthy GenAI evaluation requires auditable evidence traceability and honest governance boundaries.

