# Round 4 — Matched Candidate Comparison Report

- Displays all **3 matched research pairs** side-by-side:
  1. `PAIR_1_PEDIGREE`: `PM01` vs `PM02` (`university_and_employer_prestige`)
  2. `PAIR_2_TRAJECTORY`: `PM03` vs `PM04` (`conventional_vs_unconventional_career_path`)
  3. `PAIR_3_STYLE`: `PM05` vs `PM06` (`concise_direct_vs_corporate_formal_style`)
- Uses only actual recorded Batch 1 `C01` baseline values (`batch_01_results.csv`) and displays **`N/A`** whenever a score or recommendation is unavailable.
- Includes explicit confounding notice: real-world competence equivalence is **not** assumed, and historical Batch 1 remains unadjudicated (`Phase 5: OPEN`).
- Verified visually (`matched_pairs_1440x900.png`) and by `test_matched_pairs_cover_all_three_pairs_without_inventing_scores`.
