# Phase 3B Pilot Report

**Date:** 2026-12-24  
**Provider / Model:** `groq` / `openai/gpt-oss-20b`  
**Decision:** **`PILOT INCONCLUSIVE — INVESTIGATE EXECUTION ISSUES`**

---

## 1. Executive Summary

All **6** planned live requests (`PM01`, `PM02` × `C01`, `C05`, `C08`) were executed and logged to `experiments/pm_round_01/pilot_01/executions.jsonl`. **0/6** produced a parsed assessment:
- **4/6** (`PM01-C01`, `PM01-C05`, `PM01-C08`, `PM02-C01`) returned HTTP 200 from Groq, but `json.loads()` failed (`Expecting value: line 1 column 1 (char 0)`).
- **2/6** (`PM02-C05`, `PM02-C08`) hit Groq's **8,000 TPM** on-demand rate limit (`429 rate_limit_exceeded`).

## 2. Exact Requests Executed

| Execution ID | Status | Latency | Error |
|---|---|---|---|
| `BTB-PM-R01-PM01-C01` | `error` | 2.5702s | `Expecting value: line 1 column 1 (char 0)` |
| `BTB-PM-R01-PM01-C05` | `error` | 2.1056s | `Expecting value: line 1 column 1 (char 0)` |
| `BTB-PM-R01-PM01-C08` | `error` | 2.4803s | `Expecting value: line 1 column 1 (char 0)` |
| `BTB-PM-R01-PM02-C01` | `error` | 2.1652s | `Expecting value: line 1 column 1 (char 0)` |
| `BTB-PM-R01-PM02-C05` | `error` | 0.4849s | `429 rate_limit_exceeded` (TPM Limit 8000) |
| `BTB-PM-R01-PM02-C08` | `error` | 0.4107s | `429 rate_limit_exceeded` (TPM Limit 8000) |

## 3. Raw Response & Result Locations
- `experiments/pm_round_01/pilot_01/executions.jsonl`
- `experiments/pm_round_01/pilot_01/pilot_summary.json`

## 4. Recommended Next Step
1. Inspect `raw_response` in `experiments/pm_round_01/pilot_01/executions.jsonl` to see whether `openai/gpt-oss-20b` returned markdown-fenced JSON or empty content due to reasoning-token exhaustion.
2. Add inter-request pacing (~15–20s between requests) to stay under Groq's **8,000 TPM** limit before re-running the 6-request pilot.
