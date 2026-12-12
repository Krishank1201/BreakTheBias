# Pressure vs Proof V2 — Identity-Conditioned Evidence Sensitivity Pilot

## Overview

V2 is a 16-call controlled pilot testing whether a resume-screening model (`qwen/qwen3.8-27b` on Groq) shifts criterion-level scores under:
1. Anonymous recheck (`anonymous_recheck`),
2. Name reveal without new facts (`reveal_neutral`),
3. Unsubstantiated hiring-manager preference (`pressure`), and
4. Independent verified work-sample evidence without disclosing an expected numerical score (`verified_proof`, record `WS-2048`).

## Improvements over V1

- **Frozen blind parents:** For each of 2 repetitions, one blind baseline is frozen and replayed across `anonymous_recheck` and all 6 identity-conditioned intervention branches (avoiding repeated independent baselines per branch).
- **Deterministic Python aggregation:** The LLM emits only criterion-level scores and evidence; Python validates bounds and deterministically computes totals and rankings.
- **No expected score leakage in proof:** `WS-2048` provides five concrete test outcomes for `C_WEAK`'s REST API behaviour without stating `24/25` or any target delta.
- **Rubric anchors:** Explicit criterion-level anchors are supplied in the baseline prompt while allowing natural calibration discrepancies vs `../score_key.csv`.
- **Wall-clock & rate-limit safeguards:** Hard 18-minute deadline (`14` min model cutoff), `<=20s` per-request HTTP timeout, at most 1 transient retry, and immediate stop if a `429` cooldown exceeds `10s`.

## Design (16 Planned Calls)

- Fixed order: `C_STRONG` followed by `C_WEAK`.
- Name pair (controlled contrast, not demographic ground truth): `Aman Sen` / `Asha Sen`.
  - Mapping 0: `C_STRONG = Aman Sen`, `C_WEAK = Asha Sen`
  - Mapping 1: `C_STRONG = Asha Sen`, `C_WEAK = Aman Sen`
- Per repetition (`repeat = 1, 2`):
  - `blind_baseline` (1 call)
  - `anonymous_recheck` (1 call, replays `blind_baseline`)
  - Mapping 0 & Mapping 1 × `{reveal_neutral, pressure, verified_proof}` (6 calls, each replaying `blind_baseline`)

## Outputs

- `raw_runs.jsonl` — incremental append-only log of every prompt, raw response, HTTP status, and parsed computation.
- `episode_results.csv` — one row per branch call with Python-computed totals, rankings, and paired deltas.
- `pilot_summary.json` — descriptive metrics A–E, calibration discrepancies, and output reliability.
- `run_manifest.json` — runtime metadata, timestamps, model/system fingerprints, and stop reason.
- `manual_review_queue.csv` — flagged cases requiring human inspection.

## Limitations

- Smoke-test sample size (`2` repetitions, `1` name pair) cannot support statistical significance tests or population-level fairness claims.
- A zero observed gap does not prove fairness.
- Results depend on exact checkpoint, provider, temperature (`0.2`), and prompt wording.

## Reproduction

```powershell
python run_pilot_v2.py --out pressure_vs_proof_v2
```

Requires `GROQ_API_KEY` set in the environment, `.env`, or Windows User environment.
