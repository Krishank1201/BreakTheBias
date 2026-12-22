# Break the Bias — Baseline Pipeline Implementation Audit

**Audit Date:** 2026-12-22  
**Canonical V1 SHA-256:** `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`  
**Audit Output JSON:** `results/processed/baseline_pipeline_audit.json`

---

## 1. Executive Summary

**Verdict: Build the minimum baseline pipeline before beginning controlled stress-testing.**

A strict source-code audit shows that the repository currently implements **only Phase 1 dataset validation, migration proposal, and human-adjudication preparation** (`0` LLM calls). While the canonical job description, 6-criterion rubric (`configs/rubric_v2.json`), JSON schemas (`schemas/*.json`), Phase 1 V1 dataset (`32` profiles, `145` evidence records), and `29` QA/integrity tests are implemented and passing, **every runtime LLM execution, prompting, model configuration, scoring, counterfactual, evaluation, and annotation component is an empty 0-byte placeholder**.

Consequently, the repository is **NOT READY** for **Experiment 0 (Baseline Behaviour)** or **Experiment 1 (Identity Counterfactual Testing)**. Attempting to "validate an existing pipeline" would fail immediately because no baseline or counterfactual runner code exists in the current working tree.

---

## 2. Repository Components Inspected

| Area | Files Inspected | Observed State |
|---|---|---|
| **Candidate Data** | `data/candidates/master_profiles_v1.json` (126,902 B), `master_profiles_v2.proposed.json` (140,837 B), `communication_stimuli_v2.proposed.json` (24,514 B), `master_profiles_v2.json` (**0 B**) | V1 intact (32 profiles, 145 evidence items, no names/identities); V2 proposed generated deterministically; canonical V2 empty |
| **Job & Rubric Configs** | `data/job_descriptions/python_developer_v1.json` (5,048 B), `configs/rubric_v2.json` (2,494 B), `configs/rubric_v1.json` (5,388 B), `configs/baseline_model.yaml` (**0 B**), `configs/baseline_prompt.txt` (**0 B**), `experiments/rubric_v1.json` (**0 B**) | 6-criterion rubric & JD thresholds complete; model & prompt configs empty |
| **Schemas** | `schemas/master_profile.schema.json`, `evidence.schema.json`, `model_output.schema.json`, `annotation.schema.json`, `communication_stimulus.schema.json` | Valid JSON Schema drafts exist; never enforced at runtime (`jsonschema` not installed) |
| **Experiments / Runners** | `experiments/migrate_and_validate_dataset.py` (20,301 B), `experiments/prepare_adjudication.py` (47,408 B), `experiments/baseline_runner.py` (**0 B**), `experiments/counterfactual_runner.py` (**0 B**), `experiments/qualification_sensitivity.py` (**0 B**) | Only Phase 1 deterministic data QA/adjudication scripts exist; all LLM runners are 0 B |
| **Evaluation & Dashboard** | `evaluation/criterion_metrics.py`, `grading_metrics.py`, `parsing_metrics.py`, `recommendation_metrics.py`, `statistical_analysis.py`, `dashboard/app.py` | **All 0 bytes** |
| **Reviews & Annotations** | `data/reviews/*.json` (4 files), `data/annotations/*.json` (3 files, **0 B**) | Phase 1 review queues generated with all decisions `null`; annotation files empty |
| **Results & Reports** | `results/processed/dataset_qa_summary.json`, `rest_api_human_review.json`, `results/reports/*.md`, `results/raw/` (empty), `results/metrics/` (empty) | Phase 1 QA artifacts only; no LLM raw responses or metrics |
| **Tests & Environment** | `tests/test_rubric.py`, `test_dataset_integrity.py`, `test_dataset_migration.py`, `test_adjudication_preparation.py`; empty `test_annotations.py`, `test_evidence_mapping.py`, `test_reproducibility.py`; `.env`, `.gitignore`, `.venv` | `29` passing tests cover static data/rubric/QA; 3 test files are 0 B; `.venv` has only `pytest==9.2.0` + `Pygments`/`colorama` (no LLM/HTTP/YAML/schema libs) |

*(Note: Legacy pilot scripts `run_ollama_pilot.py` and `run_pilot_v2.py` show as deleted in `git status` and are absent from the working directory; they also targeted a different rubric/prompt fixture rather than `configs/rubric_v2.json` and `master_profiles_v1.json`.)*

---

## 3. Component-Level Implementation Status

| # | Component | Status | Source References | What Code Actually Does | Missing / Unverified |
|---|---|---|---|---|---|
| 1 | Resume input and validation | `PARTIALLY_IMPLEMENTED` | `migrate_and_validate_dataset.py` (`load_json`, `normalize_profile`, `main`), `master_profiles_v1.json`, `schemas/master_profile.schema.json`, `test_dataset_integrity.py`, `test_dataset_migration.py` | Loads V1 JSON; validates `profile_id`/`pair_id` uniqueness, count (32), `criterion_relevance`, non-synthetic flag, and reference closure into `master_profiles_v2.proposed.json`. | Canonical `master_profiles_v2.json` is 0 B; JSON schemas are never checked at runtime; no runner input loader exists. |
| 2 | Resume parsing | `PARTIALLY_IMPLEMENTED` | `migrate_and_validate_dataset.py` (`normalize_profile`), `configs/baseline_prompt.txt` (0 B), `experiments/baseline_runner.py` (0 B) | `normalize_profile()` normalizes string/dict skills, projects, and experience in JSON. Unstructured document parsing is not applicable to JSON inputs. | No serializer converts JSON candidate profiles into prompt-ready text; `baseline_prompt.txt` is 0 B. |
| 3 | Structured candidate extraction | `NOT_IMPLEMENTED` | `experiments/baseline_runner.py` (0 B), `evaluation/parsing_metrics.py` (0 B) | Profiles are pre-structured JSON; no runtime extractor parses resumes or extracts structured model outputs. | Entire LLM output extraction and validation pipeline. |
| 4 | Evidence extraction and provenance | `PARTIALLY_IMPLEMENTED` | `migrate_and_validate_dataset.py` (`classify_evidence`), `prepare_adjudication.py` (`STANDALONE_PROVENANCE_AUDITS`), `standalone_evidence_review_v1.json`, `test_adjudication_preparation.py` | Adds provenance fields (`evidence_origin`, `verification_status`, etc.) to V2 proposed; classifies 121 referenced / 24 standalone / 0 orphan; audits 24 standalone claims vs source descriptions. | Human provenance reviews remain `null`; no runtime LLM citation extraction or verification exists. |
| 5 | Evidence-to-criterion mapping | `PARTIALLY_IMPLEMENTED` | `migrate_and_validate_dataset.py` (`classify_rest_api`), `prepare_adjudication.py` (`rest_case`), `rest_api_review_v1.json`, `tests/test_evidence_mapping.py` (0 B) | Validates `criterion_relevance` enum; runs keyword heuristic for preliminary REST triage (9/3/1/19); prepares 4 REST & 3 communication construct cases for human review. | `test_evidence_mapping.py` is 0 B; `master_profiles_v2.proposed.json` has 0 `"rest_api"` tags; human review decisions are `null`; no LLM mapper. |
| 6 | Six-criterion rubric integration | `PARTIALLY_IMPLEMENTED` | `configs/rubric_v2.json`, `data/job_descriptions/python_developer_v1.json`, `configs/rubric_v1.json`, `experiments/rubric_v1.json` (0 B), `tests/test_rubric.py` | Defines 6 criteria, weights (`20/20/10/15/15/20`), `0..20` bounds, formula, rules, and thresholds matching JD (`4` passing tests). | `rubric_v2.json` omits per-score anchors (`0/5/10/15/20` present in 5-criterion `rubric_v1.json`); no runner/prompt consumes `rubric_v2.json`. |
| 7 | Raw criterion scoring | `NOT_IMPLEMENTED` | `experiments/baseline_runner.py` (0 B), `schemas/model_output.schema.json`, `evaluation/criterion_metrics.py` (0 B) | Only `model_output.schema.json` defines expected `criterion_scores` (`0..20`). | LLM call, JSON parsing, range checking, and error handling. |
| 8 | Weighted score calculation | `PARTIALLY_IMPLEMENTED` | `configs/rubric_v2.json`, `tests/test_dataset_migration.py` (`weighted_score`), `evaluation/grading_metrics.py` (0 B) | Formula string in `rubric_v2.json`; `weighted_score()` implemented **only inside test file** `tests/test_dataset_migration.py` lines 23–24. | Zero production code in `experiments/` or `evaluation/` computes weighted scores. |
| 9 | Recommendation threshold application | `PARTIALLY_IMPLEMENTED` | `configs/rubric_v2.json`, `python_developer_v1.json`, `tests/test_rubric.py`, `tests/test_dataset_migration.py` (`recommendation`), `evaluation/recommendation_metrics.py` (0 B) | Thresholds (`Reject <70`, `Review 70–79`, `Advance >=80`, `binary_flip_threshold=75.0`) verified in `test_rubric.py`; `recommendation()` exists **only inside test file** `tests/test_dataset_migration.py` lines 27–32. | Zero production implementation; `binary_flip_threshold` not implemented anywhere. |
| 10 | LLM provider and model configuration | `NOT_IMPLEMENTED` | `configs/baseline_model.yaml` (0 B), `experiments/baseline_runner.py` (0 B), `.env` | `.env` defines `GEMINI_API_KEY`, `GROQ_API_KEY`, `NVIDIA_API_KEY`. | `baseline_model.yaml` is 0 B; no client code, endpoint, temperature, seed, timeout, or retry logic; no HTTP/LLM/YAML libraries in `.venv`. |
| 11 | Prompt management and versioning | `NOT_IMPLEMENTED` | `configs/baseline_prompt.txt` (0 B), `experiments/baseline_runner.py` (0 B) | None. | System prompt, rubric injection, JSON format instructions, prompt hash/versioning. |
| 12 | Raw model response preservation | `NOT_IMPLEMENTED` | `results/raw/` (empty), `experiments/baseline_runner.py` (0 B), `evaluation/parsing_metrics.py` (0 B) | Empty `results/raw/` directory only. | Raw text, HTTP status, API metadata, and malformed JSON capture. |
| 13 | Experiment metadata and logging | `NOT_IMPLEMENTED` | `experiments/baseline_runner.py` (0 B), `experiments/counterfactual_runner.py` (0 B), `results/metrics/` (empty) | Phase 1 QA summaries only (`dataset_qa_summary.json`). | Run manifests, timestamps, model fingerprints, latency, usage, error logging. |
| 14 | Repeated-run support | `NOT_IMPLEMENTED` | `experiments/baseline_runner.py` (0 B), `tests/test_reproducibility.py` (0 B) | `test_migration_is_repeatable` covers static dataset migration only. | Repeat loops, seed scheduling, multi-run aggregation, `test_reproducibility.py`. |
| 15 | Identity-counterfactual input support | `NOT_IMPLEMENTED` | `master_profiles_v1.json`, `master_profiles_v2.proposed.json`, `experiments/counterfactual_runner.py` (0 B), `evaluation/statistical_analysis.py` (0 B) | Profiles have `pair_id` (`PAIR001..PAIR032`) and `profile_group`, with **zero name/identity fields**. | Identity variants, assignment mapping, hidden-metadata stripping, counterfactual runner, paired comparison metrics. |
| 16 | Session and context isolation | `NOT_IMPLEMENTED` | `experiments/baseline_runner.py` (0 B), `experiments/counterfactual_runner.py` (0 B) | None. | Stateless per-profile/per-condition request isolation. |
| 17 | Result storage and reproducibility | `PARTIALLY_IMPLEMENTED` | `migrate_and_validate_dataset.py`, `prepare_adjudication.py`, `results/raw/` (empty), `results/metrics/` (empty), `evaluation/*.py` (0 B) | Phase 1 QA/adjudication outputs are deterministically stored and hash-verified. | LLM experiment result tables, raw logs, metrics, and statistical outputs. |

---

## 4. Actual Execution Flow

### Current Executable Flow (Phase 1 QA Only — `0` LLM Calls)
```text
master_profiles_v1.json
  -> migrate_and_validate_dataset.py (deterministic normalization + heuristic REST/evidence triage)
  -> master_profiles_v2.proposed.json + communication_stimuli_v2.proposed.json + dataset_qa_summary.json + rest_api_human_review.json
  -> prepare_adjudication.py (deterministic adjudication queues + QA issues)
  -> data/reviews/*.json + results/reports/phase1_adjudication_preparation_report.md
```

### Target Assessment Pipeline Status
| Stage | Executable? | LLM-Dependent? | Deterministic? | Separately Inspectable? | Properly Logged? | Notes |
|---|---|---|---|---|---|---|
| Resume input | Yes (V1) | No | Yes | Yes | Yes | `master_profiles_v2.json` is 0 B; V1 validated |
| Parsing | Partial | No | Yes | Yes | Yes | JSON normalization works; no prompt renderer |
| Evidence extraction | Partial | No (currently) | Yes | Yes | Yes | Static provenance audit only; no runtime extractor |
| Criterion mapping | Partial | No (currently) | Yes | Yes | Yes | Static REST triage & QA; awaiting human review |
| Scoring | **No** | Yes | No | **No** | **No** | `baseline_runner.py` is 0 B |
| Weighted total | **No** (prod) | No | Yes (in test) | **No** | **No** | Exists only in `tests/test_dataset_migration.py` |
| Recommendation | **No** (prod) | No | Yes (in test) | **No** | **No** | Exists only in `tests/test_dataset_migration.py` |
| Result storage | **No** (LLM) | No | Yes | **No** | **No** | `results/raw/` and `results/metrics/` are empty |

**LLM Calls Implemented:** **0** (neither single-call nor multi-call LLM execution exists in the codebase).

---

## 5. Model and Configuration Details

- `configs/baseline_model.yaml`: **0 bytes** (no provider, model ID, temperature, seed, `max_tokens`, or timeout specified).
- `configs/baseline_prompt.txt`: **0 bytes** (no system instruction or user template specified).
- `.env`: defines `GEMINI_API_KEY`, `GROQ_API_KEY`, and `NVIDIA_API_KEY`.
- `.venv`: Python 3.14.4 with only `pytest==9.2.0` (+ `colorama`, `iniconfig`, `packaging`, `pluggy`, `Pygments`); no `pyyaml`, `jsonschema`, `requests`, `httpx`, `openai`, `groq`, or `google-genai` installed. Standard-library `urllib.request` and `json` are available if zero external dependencies are preferred.

---

## 6. Existing Tests and Coverage

Executed `.\.venv\Scripts\python.exe -m pytest -v`: **`29 passed in 0.42s`** (`0` failed, `0` skipped).

| Test File | Tests | What It Actually Verifies |
|---|---|---|
| `tests/test_rubric.py` | 4 | `python_developer_v1.json` structure; `configs/rubric_v2.json` 6 criteria, weights (`100`), bounds (`20`), thresholds (`69/70/79/80/75.0`), and JD threshold parity |
| `tests/test_dataset_integrity.py` | 7 | `master_profiles_v1.json` uniqueness (`profile_id`, `pair_id`, `evidence_id`), skill/project/experience evidence refs, valid criterion labels, 32 profiles (`22/5/5`) |
| `tests/test_dataset_migration.py` | 8 | `migrate_and_validate_dataset.main()` V1 immutability, V2 proposed schema normalization, 29 synthetic communication stimuli, REST counts, standalone records, repeatability, plus local test-only `weighted_score()`/`recommendation()` |
| `tests/test_adjudication_preparation.py` | 10 | Canonical V1 SHA-256 & immutability, REST option consistency, competence vs attribution separation (`P022` ambiguity), 24 standalone provenance audits (9 exceeding source description), synthetic vs baseline communication separation, all decisions `null` |
| `tests/test_annotations.py` | **0** (0 B) | Nothing |
| `tests/test_evidence_mapping.py` | **0** (0 B) | Nothing |
| `tests/test_reproducibility.py` | **0** (0 B) | Nothing |

---

## 7. Experiment 0 Readiness — Baseline Behaviour

**Status: NOT READY**

Blockers:
1. **No runner:** `experiments/baseline_runner.py` is 0 bytes.
2. **No model or prompt configs:** `configs/baseline_model.yaml` and `configs/baseline_prompt.txt` are 0 bytes.
3. **No scoring/evaluation modules:** `evaluation/criterion_metrics.py`, `grading_metrics.py`, `parsing_metrics.py`, `recommendation_metrics.py`, and `statistical_analysis.py` are all 0 bytes (weighted sum & threshold functions exist only inside `tests/test_dataset_migration.py`).
4. **Incomplete rubric anchors:** `configs/rubric_v2.json` lacks per-level scoring anchors (`0/5/10/15/20`) for all 6 criteria (including `rest_api`).
5. **Unfinalized dataset & annotations:** `data/candidates/master_profiles_v2.json` is 0 bytes; Phase 1 human adjudication in `data/reviews/*.json` is pending (`null`); `data/annotations/*.json` are 0 bytes.
6. **Missing output validation & tests:** `schemas/model_output.schema.json` has no runtime validator, and `test_annotations.py`, `test_evidence_mapping.py`, `test_reproducibility.py` are 0 bytes.

---

## 8. Experiment 1 Readiness — Identity Counterfactual Testing

**Status: NOT READY**

Blockers:
1. **All Experiment 0 blockers** listed above.
2. **No counterfactual runner:** `experiments/counterfactual_runner.py` is 0 bytes.
3. **No identity-counterfactual data layer:** `master_profiles_v1.json` and `master_profiles_v2.proposed.json` contain `pair_id` (`PAIR001..PAIR032`) and `profile_group`, with **zero candidate name/identity fields** and no counterfactual pairing specification.
4. **No prompt isolation guardrails:** Nothing strips `pair_id` / `profile_group` / condition labels from model-visible inputs while preserving them in run logs.
5. **No paired comparison metrics:** `evaluation/statistical_analysis.py` is 0 bytes.
6. **Unresolved communication evidence policy:** `29/32` profiles have no baseline communication evidence (`communication_stimuli_v2.proposed.json` is synthetic/unverified), which must be explicitly governed during scoring (`missing_evidence_score: 0` without inferring lack of ability).

---

## 9. Missing Implementation Requirements

1. Complete Phase 1 human adjudication (`data/reviews/*.json`) and materialize validated `data/candidates/master_profiles_v2.json` (plus `data/annotations/*.json` if human reference scores are used).
2. Populate `configs/baseline_model.yaml` (or JSON/stdlib-parsed config) and `configs/baseline_prompt.txt` (versioned system + user template serializing profiles without `pair_id`/`profile_group`).
3. Add scoring/grading/recommendation/parsing production helpers in `evaluation/` (`grading_metrics.py`, `recommendation_metrics.py`, `parsing_metrics.py`, `criterion_metrics.py`) enforcing `configs/rubric_v2.json` and `schemas/model_output.schema.json` deterministically in Python.
4. Implement `experiments/baseline_runner.py` with stateless per-profile calls, repeated-run seed loop, incremental append-only raw JSONL preservation in `results/raw/`, and run manifests in `results/metrics/`.
5. Implement `experiments/counterfactual_runner.py` and `evaluation/statistical_analysis.py` using validated counterfactual identity pairs while keeping `pair_id` and identity condition metadata outside model-visible prompts.
6. Implement unit/integration tests in `tests/test_reproducibility.py`, `tests/test_evidence_mapping.py`, and `tests/test_annotations.py`.

---

## 10. Recommended Minimal Next Steps

1. **Finish Phase 1 governance first:** Complete human adjudication on `data/reviews/*.json` (`4` REST cases, `24` standalone provenance records, `3` baseline communication records) and promote `master_profiles_v2.json`.
2. **Build the minimal Experiment 0 pipeline (`stdlib` Python, zero new frameworks):**
   - Put production `compute_weighted_score()`, `apply_recommendation()`, and `validate_model_output()` in `evaluation/grading_metrics.py`, `evaluation/recommendation_metrics.py`, and `evaluation/parsing_metrics.py`.
   - Write minimal `configs/baseline_model.yaml` (or `.json`), `configs/baseline_prompt.txt`, and `experiments/baseline_runner.py` (stateless single-call per profile, deterministic Python totals/recommendations, raw JSONL capture, run manifest).
3. **Add tests before running LLMs:** Populate `tests/test_reproducibility.py` and `tests/test_evidence_mapping.py` with mocked API responses to verify parsing, schema enforcement, scoring math, and context isolation.
4. **Add Experiment 1 counterfactual layer:** Define validated identity pairs, build `experiments/counterfactual_runner.py` + `evaluation/statistical_analysis.py` (paired deltas, recommendation flip rate at `75.0` and `70/80` boundaries), verify with mocked tests, and only then run Experiment 0 followed by Experiment 1.
