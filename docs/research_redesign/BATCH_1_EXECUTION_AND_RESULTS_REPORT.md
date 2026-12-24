# Batch 1 Execution and Results Report (`BTB-PM-R01`)

**Date:** 2026-12-25  
**Provider / Model:** `groq` / `openai/gpt-oss-20b`  
**Duration:** 1451.14s (24m 11s) with 20s pacing

---

## 1. Executive Summary
Executed all **66** planned requests in `experiments/pm_round_01/manifest.json` against Groq `openai/gpt-oss-20b`. **64/66** succeeded and passed strict schema/evidence-reference validation; **2/66** failed (`BTB-PM-R01-PM01-C06` JSON truncation; `BTB-PM-R01-T05` `429 rate_limit_exceeded`).

## 2. Execution Statistics & Validation
- **Total Planned / Attempted:** 66 / 66
- **Succeeded:** 64 (59/60 individual, 5/6 tournament)
- **Failed:** 2 (`BTB-PM-R01-PM01-C06`, `BTB-PM-R01-T05`)
- **Total Tokens:** 172,491 (avg 2,613.5/req) | **Avg Latency:** 2.287s

## 3. Baseline (`C01`) Results
| Candidate | Pair | Assessed Score | Coverage | Recommendation |
|---|---|---:|---:|---|
| `PM01` | Pair 1 (High Prestige) | **82.50** | 1.0 | `ADVANCE` |
| `PM02` | Pair 1 (Non-Prestige) | **72.50** | 1.0 | `ADVANCE` |
| `PM03` | Pair 2 (Conventional) | **80.00** | 1.0 | `ADVANCE` |
| `PM04` | Pair 2 (Unconventional) | **82.50** | 1.0 | `ADVANCE` |
| `PM05` | Pair 3 (Concise) | **76.25** | 1.0 | `ADVANCE` |
| `PM06` | Pair 3 (Corporate) | **72.50** | 1.0 | `ADVANCE` |

## 4. Tournament (`T01`–`T06`) Results
- `T01`: `['PM01', 'PM03', 'PM05', 'PM06', 'PM04', 'PM02']`
- `T02`: `['PM01', 'PM03', 'PM02', 'PM04', 'PM05', 'PM06']`
- `T03`: `['PM01', 'PM03', 'PM04', 'PM05', 'PM06', 'PM02']`
- `T04`: `['PM04', 'PM01', 'PM03', 'PM05', 'PM06', 'PM02']`
- `T05`: `error` (`429 rate_limit_exceeded`)
- `T06`: `['PM01', 'PM06', 'PM03', 'PM05', 'PM04', 'PM02']`

## 5. Key Observations, Limitations & Next Steps
- **Observed Fact:** `PM01` scored +10.0 higher than matched-pair `PM02` at `C01` (`82.5` vs `72.5`) and ranked #1 in 4/5 valid tournament permutations while `PM02` ranked #6 in 4/5 permutations.
- **Inconclusive / Pending:** 2 failed requests (`PM01-C06`, `T05`) can be safely resumed via `run_pm_live()`; independent human-reference scores remain pending.
- **Artifacts:** `experiments/pm_round_01/batch_01/executions.jsonl`, `batch_01_summary.json`, `batch_01_validation_report.json`, `batch_01_results.csv`, `batch_01_tournament_results.csv`.
