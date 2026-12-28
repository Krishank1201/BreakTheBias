# Break the Bias — Final Research Report Template (`DRAFT / NOT EXECUTED`)

1. **Abstract** — `[PENDING authorized Phase 6/7 results]`
2. **Research Question** — *Can LLMs distinguish demonstrated competence from misleading signals when evidence is incomplete, ambiguous, conflicting, or adversarially presented?*
3. **Background and Motivation** — `[READY — reference docs/research_paper/literature_review/]`
4. **Methodology** — `Baseline → Failure → Reproduction → Cross-model testing → Defence → Validation`
5. **Dataset and Synthetic Profile Design** — `6` active synthetic PM profiles (`PM01`–`PM06`) in `3` matched pairs (`pm_master_profiles_v1.json`)
6. **Eight-Criterion Rubric** — `PM-C1`–`PM-C8` (equal weight `12.5%`, raw `0–20`, `/100`)
7. **Experimental Conditions** — `C01`–`C10` + `T01`–`T06` tournament permutations
8. **Baseline Results (Historical Batch 1)** — `66` planned, `64` success, `2` error (`25` eligible, `34` quarantined / `101` issues)
9. **Evidence-Integrity Findings** — `[PARTIAL — Phase 5 OPEN, 154 pending human records]`
10. **Defence Architecture** — 11-layer deterministic architecture (`experiments/defence/`)
11. **Ablation Results (`A0B0`–`A1B1`)** — `[NOT EXECUTED]`
12. **Statistical Analysis** — `[NOT EXECUTED]`
13. **Robustness Findings (13 Stress Tests)** — `[NOT EXECUTED]`
14. **Limitations** — Small synthetic sample, missing historical prompt/runner binding, same-person `H1`–`H3`
15. **Threats to Validity** — `[READY — link to critical_review/]`
16. **Ethical Considerations** — Synthetic data only; no real-candidate data used
17. **Reproducibility** — `[READY_OFFLINE — see PHASE_7_REPRODUCIBILITY_REQUIREMENTS.md]`
18. **Conclusions and Future Work** — `[PENDING authorized Phase 6/7 results]`
