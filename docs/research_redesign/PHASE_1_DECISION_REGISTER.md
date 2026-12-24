# Phase 1: Decision Register (Final Refinement)

## Confirmed Decisions
1. **Rubric:** 8 PM criteria, provisional equal weights of **12.5** each (total 100).
2. **Score vs Coverage:** Separate `assessed_score` and `evidence_coverage`; `evidence_coverage < 0.50` triggers recommendation-level `INSUFFICIENT_EVIDENCE`.
3. **Matched Pairs:** 6 candidates in 3 matched pairs (Pedigree, Trajectory, Language Style); formatting isolated in `C03`.
4. **Conditions:** `C01`–`C10` use actual payload/prompt transformations.
5. **Tournament:** Separate 6-candidate ranking task using a **6-permutation Latin square** (6 requests).
6. **Preservation:** All historical Python artefacts (`master_profiles_v1.json`, `flash_lite_round_01/`, `gpt_oss_20b_round_01/`, `reviewer_01.json`) remain untouched.

## Remaining Unresolved Decisions
- Human-reviewer validation of the `0.50` minimum `evidence_coverage` threshold during PM adjudication.
