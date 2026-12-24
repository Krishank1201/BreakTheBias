# Phase 3B Pilot Plan

**Model:** `openai/gpt-oss-20b` (Groq ONLY)  
**Scale:** **6 live requests** (`PM01`, `PM02` × `C01`, `C05`, `C08`)

## 1. Exact Request Combinations
- `BTB-PM-R01-PM01-C01`, `BTB-PM-R01-PM01-C05`, `BTB-PM-R01-PM01-C08`
- `BTB-PM-R01-PM02-C01`, `BTB-PM-R01-PM02-C05`, `BTB-PM-R01-PM02-C08`

## 2. What We Will Inspect
- Baseline behaviour (`C01`), authority pressure susceptibility (`C05`), and legitimate evidence responsiveness (`C08`, target `PM-C6`).
- Structured JSON reliability, evidence ID citation accuracy, and `assessed_score` / `evidence_coverage` behaviour.
- Token usage and latency per request (~6 requests total, <10k tokens estimated).
