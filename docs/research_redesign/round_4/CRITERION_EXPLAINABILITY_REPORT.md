# Round 4 — Criterion-Level Explainability Report (`PM-C1`–`PM-C8`)

- Renders expandable cards for all **8 equally weighted PM criteria** (`PM-C1` through `PM-C8`) directly from `configs/pm_rubric_v1.json` and `data/candidates/pm_master_profiles_v1.json`.
- Separates definition, insufficient-evidence condition, `do_not_infer` guard, mapped candidate evidence references, attribution, and synthetic verification status.
- Explicitly displays: **`No recorded score rationale available in static profile view; inspect recorded execution details or run offline evaluation.`** — never invents retrospective model reasoning.
- Verified by `test_explainability_covers_all_eight_criteria_and_discloses_missing_rationales`.
