# Phase 1: Repository Audit

**Date:** 2026-12-23  
**Repository:** `d:\Krish\GHCI\BreakTheBias`  
**Current Experiment:** `BTB-GPTOSS20B-R01` (Groq / `openai/gpt-oss-20b`, unexecuted)

---

## 1. Repository & Experiment Status
- **Tests:** `python -m pytest -q` passes **78/78** tests.
- **Live Executions:** **0** live requests executed for `BTB-GPTOSS20B-R01` (`executions.jsonl` does not exist) or `BTB-FL35-R01` (archived/unexecuted).
- **Dataset:** `data/candidates/master_profiles_v1.json` (32 Junior Python Developer profiles, SHA-256 `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`) intact.
- **Human Reference:** `data/annotations/reviewer_01.json` holds the provisional AI-assisted draft for 5 Python profiles; `reviewer_02.json` and `adjusted_reference_scores.json` are 0 bytes.

## 2. Dependency Chain & Role-Specific Coupling
`Candidate Dataset -> Candidate Schema -> Prompt Builder -> Manifest -> Runner -> Provider Adapter -> Response Validation -> Execution Storage -> Metrics -> Human Reference -> Dashboard`

| Component | Role-Independent? | Python-Role Coupling |
|---|---|---|
| `providers/groq_provider.py`, `providers/base.py`, `providers/config.py` | **Yes** | None |
| `experiments/round_01_pinning.py` | **Yes** | None (pinned to `groq` / `openai/gpt-oss-20b`) |
| `experiments/baseline_runner.py` (`run_round_01`, checkpoint/resume) | **Mostly** | `build_assessment_prompt()` hardcodes `"ROLE: Junior Python Developer"` and `master_profiles_v1.json` |
| `configs/rubric_v2.json`, `configs/baseline_prompt.txt` | **No** | Python Programming, CS Fundamentals, REST API Fundamentals |
| `data/candidates/master_profiles_v1.json` | **No** | Junior Python Developer profiles |
| `evaluation/grading_metrics.py` | **Mostly** | Imports `RUBRIC_WEIGHTS` from `human_reference_gate.py` |
| `experiments/human_reference_gate.py` | **No** | Hardcodes 6 Python `RUBRIC_WEIGHTS` |
| `dashboard/app.py` | **Mostly** | Reads `RUBRIC_WEIGHTS` and `manifest.json` |

## 3. Preservation Requirements
- Preserve `data/candidates/master_profiles_v1.json`, `experiments/flash_lite_round_01/`, `experiments/gpt_oss_20b_round_01/`, and `data/annotations/reviewer_01.json` untouched as historical artefacts.
