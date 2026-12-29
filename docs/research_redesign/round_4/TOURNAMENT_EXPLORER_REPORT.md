# Round 4 — Tournament Explorer Report (`T01`–`T06`)

- Displays all **6 recorded tournament permutations** directly from `experiments/pm_round_01/batch_01/batch_01_tournament_results.csv`.
- **5 succeeded** (`T01`, `T02`, `T03`, `T04`, `T06`) with exact `candidate_order`, `ranked_candidates`, and `total_tokens`.
- **`T05` errored** (`quota_exhausted: HTTP 429 rate limit reached for openai/gpt-oss-20b`); displays **`N/A`** for ranking and tokens — zero invented rankings.
- Verified visually (`tournaments_t01_t06_1440x900.png`) and by `test_tournaments_t01_to_t06_preserve_t05_error_without_invented_rankings`.
