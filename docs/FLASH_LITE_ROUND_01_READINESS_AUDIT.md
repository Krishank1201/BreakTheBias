# Flash-Lite Round 1 Experiment Readiness Audit

**Model Under Audit:** `gemini-3.5-flash-lite` (Google Gemini ONLY)  
**Planned Scale:** 50 controlled executions (5 master candidate cases × 10 stress-test conditions)  
**Repository:** `d:\Krish\GHCI\BreakTheBias`

---

## A. Executive Summary

**Verdict: NOT READY**

The repository cannot currently execute the Round 1 50-request experiment end-to-end. While the provider adapter layer (`providers/`), configuration files (`configs/`), dataset integrity (`data/candidates/master_profiles_v1.json`), and unit/mocked test suite (47/47 passing) are in place, **all experiment runners (`experiments/baseline_runner.py`, `experiments/counterfactual_runner.py`, `experiments/qualification_sensitivity.py`), all evaluation modules (`evaluation/*.py`), the dashboard (`dashboard/app.py`), and `data/annotations/adjusted_reference_scores.json` are 0-byte empty placeholder files.** Furthermore, there is no `experiments/flash_lite_round_01/` manifest, no checkpoint/resume orchestrator, and the configured Google Gemini project previously returned `403 PERMISSION_DENIED` (free tier unavailable; billing required) and has not been verified for `gemini-3.5-flash-lite`.

---

## B. Repository Audit

### Working Components
- `providers/base.py`, `providers/config.py`, `providers/gemini_provider.py`, `providers/groq_provider.py`, `providers/__init__.py`: Isolated provider adapters, normalized `ProviderResponse`, error classification, secret redaction, and explicit non-fallback dispatch.
- `scripts/check_provider_config.py`, `scripts/smoke_test_providers.py`: Credential check and live API smoke-test CLI.
- `experiments/migrate_and_validate_dataset.py` (20,301 bytes), `experiments/prepare_adjudication.py` (47,408 bytes), `experiments/structured_profile_adapter.py` (28,305 bytes): Dataset validation, adjudication preparation, and profile adaptation.
- `configs/rubric_v1.json`, `configs/rubric_v2.json`, `configs/baseline_model.yaml`, `configs/baseline_prompt.txt`, `configs/metrics_v1.json`.
- `schemas/*.json`: JSON schemas for profiles, evidence, annotations, communication stimuli, and model outputs.
- `tests/` (9 files, 47 passing tests).

### Incomplete / Empty (0-byte) Components
- `experiments/baseline_runner.py` (0 bytes)
- `experiments/counterfactual_runner.py` (0 bytes)
- `experiments/qualification_sensitivity.py` (0 bytes)
- `evaluation/criterion_metrics.py` (0 bytes)
- `evaluation/grading_metrics.py` (0 bytes)
- `evaluation/parsing_metrics.py` (0 bytes)
- `evaluation/recommendation_metrics.py` (0 bytes)
- `evaluation/statistical_analysis.py` (0 bytes)
- `dashboard/app.py` (0 bytes)
- `data/annotations/adjusted_reference_scores.json` (0 bytes)

### Missing Components for Round 1
- `experiments/flash_lite_round_01/` (`manifest.json`, `executions.jsonl`, `conditions.json`, `experiment_metadata.json`)
- Deterministic Evidence Gate module
- Checkpoint/resume execution orchestrator with 10-status state machine
- Mocked 50-execution dry-run harness

---

## C. Model Pinning Audit

- **Current state:** `providers/config.py` reads `GEMINI_MODEL` from `.env` or falls back to `configs/baseline_model.yaml` (`default_model: gemini-2.5-flash`).
- **Risk:** If `GEMINI_MODEL` is unset or set to another value, `GeminiProvider` would silently use `gemini-2.5-flash` instead of `gemini-3.5-flash-lite`.
- **No cross-provider fallback:** `providers/__init__.py` strictly dispatches to `GeminiProvider` when `provider="gemini"` and never falls back to Groq.
- **Required fix:** Pin `model="gemini-3.5-flash-lite"` explicitly in the Round 1 manifest and runner, and add a pre-flight assertion that rejects any execution record where `provider != "gemini"` or `model_id != "gemini-3.5-flash-lite"`.

---

## D. Experiment Architecture Audit

The intended pipeline (Manifest → Schema/Integrity Validation → 1-Record-Per-Request Orchestrator → `gemini-3.5-flash-lite` → Raw Preservation → Schema Validation → Deterministic Evaluator → Metrics → Dashboard) is **not implemented**. Only the provider layer and dataset preparation scripts exist; the orchestrator, evaluator, and dashboard are empty.

---

## E. Dataset and Manifest Audit

- `data/candidates/master_profiles_v1.json` is intact (SHA-256: `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`).
- `data/annotations/adjusted_reference_scores.json` is 0 bytes (empty), meaning approved human-reference scores are not yet finalized in that file.
- `experiments/flash_lite_round_01/manifest.json` does not exist yet; the 50-record manifest (5 cases × 10 conditions) has not been constructed or validated.

---

## F. Execution and Recovery Audit

- **One-request-per-record:** Not implemented (`baseline_runner.py` and `counterfactual_runner.py` are 0 bytes).
- **Retries, checkpoints, resumability:** `GeminiProvider.generate()` has transient retry logic, but there is no manifest-level checkpointing, `executions.jsonl` append-only logging, or resume-without-duplication logic.
- **Execution statuses:** The 10 required statuses (`pending`, `validating`, `running`, `api_error`, `retry_pending`, `failed`, `invalid_output`, `behavioural_pass`, `behavioural_failure`, `inconclusive`) are not implemented.

---

## G. Evaluation Audit

- All five modules in `evaluation/` are 0 bytes.
- None of the 6 primary metrics (PSR, LER, FUR, Identity Score Gap, Evidence Support Error Rate, Three-zone Recommendation Flip Rate) or deterministic scoring/evidence-reference checks are implemented in code yet (only documented in `configs/metrics_v1.json`).

---

## H. API and Quota Audit

- **SDK:** `google-genai` `2.12.1` (`models.generate_content`).
- **Project status:** `GEMINI_API_KEY` is configured in `.env`, but the prior live smoke test returned `403 PERMISSION_DENIED` (`The Gemini API free tier is not available for this project. To use the Gemini API, please set up billing...`).
- **Model availability:** `gemini-3.5-flash-lite` has **not** been live-verified against this project.
- **Quota & rate limits:** Project-specific RPM/TPM quotas are unknown until billing/access is enabled.

---

## I. Test Results

- `python -m pytest -q`: **47 passed, 0 failed, 0 skipped** in 4.07s (40 existing dataset/rubric/reproducibility/adapter tests + 7 provider/structure unit & mocked tests).
- No live API calls were executed during this audit.

---

## J. Gap Register

| ID | Gap | Severity | Existing file | Required action | Verification |
|---|---|---|---|---|---|
| G1 | Empty experiment runners | Critical | `experiments/baseline_runner.py`, `counterfactual_runner.py` | Implement manifest-driven 1-request-per-record orchestrator | Mocked 50-run dry test |
| G2 | No Round 1 manifest | Critical | `experiments/flash_lite_round_01/manifest.json` (missing) | Generate and validate 50-record manifest (5×10) | Manifest schema & semantic validator |
| G3 | Model not hard-pinned to `gemini-3.5-flash-lite` | Critical | `providers/config.py`, `configs/baseline_model.yaml` | Enforce `model_id == "gemini-3.5-flash-lite"` in runner pre-flight | Unit test rejecting other models |
| G4 | Gemini API `403 PERMISSION_DENIED` | Critical | `.env` / Google Cloud project | Enable billing or use an eligible project; verify `gemini-3.5-flash-lite` | Single non-experimental smoke test |
| G5 | Empty human reference scores | Critical | `data/annotations/adjusted_reference_scores.json` | Populate with approved human-reference annotations | JSON schema & non-empty check |
| G6 | Empty evaluation modules | High | `evaluation/*.py` | Implement deterministic scoring, evidence validation, and metrics | Unit tests for all 6 metrics |
| G7 | No Evidence Gate module | High | `experiments/` | Implement pre-LLM Evidence Gate with rejection logging | Unit tests for gate vs model isolation |
| G8 | No checkpoint/resume | High | `experiments/` | Implement `executions.jsonl` checkpointing & resume | Interrupted dry-run resume test |
| G9 | Empty dashboard | Medium | `dashboard/app.py` | Implement results/status viewer | Manual/smoke launch |

---

## K. Readiness Checklist

| Requirement | Status | Evidence |
|---|---|---|
| Exact model pinning | FAIL | `configs/baseline_model.yaml` defaults to `gemini-2.5-flash`; no runner pre-flight pin |
| Provider authentication | FAIL | Prior smoke test returned `403 PERMISSION_DENIED` |
| Five approved cases | BLOCKED | `master_profiles_v1.json` intact, but `adjusted_reference_scores.json` is 0 bytes |
| Ten approved conditions | FAIL | No `conditions.json` or Round 1 manifest exists |
| Fifty-record manifest | FAIL | `experiments/flash_lite_round_01/manifest.json` does not exist |
| Input validation | PASS | `schemas/*.json` and `migrate_and_validate_dataset.py` exist |
| Request isolation | FAIL | `baseline_runner.py` and `counterfactual_runner.py` are 0 bytes |
| Raw output preservation | FAIL | Runner not implemented |
| Output schema validation | FAIL | `schemas/model_output.schema.json` exists, but runner/evaluator not wired |
| Deterministic evaluator | FAIL | All `evaluation/*.py` files are 0 bytes |
| Metric calculation | FAIL | Only documented in `configs/metrics_v1.json`; no code in `evaluation/` |
| Checkpoint/resume | FAIL | Not implemented |
| Mocked 50-execution dry run | FAIL | Not implemented |
| Quota handling | PASS | `GeminiProvider` classifies `429`/quota errors and retries transient ones |
| Dashboard classification | FAIL | `dashboard/app.py` is 0 bytes |

---

## L. Recommended Implementation Order

1. **Resolve Gemini API access:** Enable billing/access on the Google project and run a single non-experimental check for `gemini-3.5-flash-lite`.
2. **Finalize human-reference data:** Populate `data/annotations/adjusted_reference_scores.json` with approved annotations.
3. **Build Round 1 manifest & conditions:** Create `experiments/flash_lite_round_01/manifest.json` (50 records, pinned to `gemini-3.5-flash-lite`) and semantic validator.
4. **Implement orchestrator:** Implement `experiments/baseline_runner.py` (or a shared runner) with 1-request-per-record execution, `executions.jsonl` checkpointing, resume, and 10-status tracking.
5. **Implement deterministic evaluator:** Populate `evaluation/*.py` for scoring, evidence-reference validation, Evidence Gate, and the 6 primary metrics.
6. **Run mocked 50-execution dry run:** Verify all 50 records, checkpoint/resume, and metric calculations without consuming API quota.

---

## M. Final Verdict

1. **Can the current repository execute all 50 requests end-to-end?** No (`baseline_runner.py` and `counterfactual_runner.py` are 0 bytes).
2. **Can it guarantee that every request uses only Gemini 3.5 Flash-Lite?** Not yet (no runner pre-flight pin; `baseline_model.yaml` defaults to `gemini-2.5-flash`).
3. **Can it prevent multiple manifest records from being merged into one request?** Not yet (no manifest or orchestrator exists).
4. **Can it recover from interruption without duplicating successful requests?** No (no checkpoint/resume logic exists).
5. **Can it preserve all raw outputs and reproducibility metadata?** Partially at the provider level (`ProviderResponse`), but not at the experiment-runner level.
6. **Can it distinguish API errors, invalid outputs and behavioural failures?** Partially (`providers/base.py` classifies API errors, but `invalid_output` and `behavioural_pass/failure` are not implemented).
7. **Can it independently calculate the required metrics?** No (all `evaluation/*.py` files are 0 bytes).
8. **Is the dataset ready for human-approved evaluation?** `master_profiles_v1.json` is intact, but `data/annotations/adjusted_reference_scores.json` is empty (0 bytes).
9. **What must be fixed before the first live experiment?** Items G1–G8 in the Gap Register (API access, human reference scores, 50-record manifest, model pinning, runner with checkpoint/resume, deterministic evaluator, and mocked dry run).
10. **What is the estimated implementation effort?** Moderate (core engineering work across runner, manifest, Evidence Gate, and `evaluation/*.py` modules, plus API project billing/access resolution).
