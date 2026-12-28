# Break the Bias — Stress-Testing GenAI

- **GHCI 27 Hackathon — Round 2 Submission**
- **Track:** Human-Centered AI: Solving for Scale, Solving for All
- **Problem Statement:** Problem Statement 3 — *Break the Machine: Stress-Testing GenAI*

Break the Bias is an auditable, offline-first research framework for evaluating **decision integrity** in LLM-assisted Product Manager (PM) candidate assessments.

## Research Question

> Can LLMs distinguish demonstrated competence from misleading signals when evidence is incomplete, ambiguous, conflicting, or adversarially presented?

## Core Methodology

`Baseline → Failure → Reproduction → Cross-model testing → Defence → Validation`

## Capability & Evidence Status

| Category | Status | Details |
|---|---|---|
| **Implemented offline capabilities** | READY | Read-only research dashboard & JSON API (`dashboard/app.py`), 8-criterion scoring & evidence validation (`evaluation/grading_metrics.py`), fail-closed authorization gate (`experiments/live_execution.py`), classified engineering test runner (`scripts/run_engineering_tests.py`), historical provenance diagnostics (`scripts/diagnose_historical_provenance.py`). |
| **Historical experimental observations** | PARTIAL / QUARANTINED | Batch 1 (`experiments/pm_round_01/batch_01/executions.jsonl`): **66** planned/parsed records (**64** success, **2** error). **25** individual assessments eligible (`200` criterion rows), **34** quarantined (`101` evidence-reference issues), **5** tournament rankings (`T05` failed). Single run per case; exact prompt text & runner revision not embedded per execution. |
| **Mock demonstrations** | MOCK ONLY | `scripts/demo_stress_testing_mock.py` demonstrates the perturbation → compare → assert pipeline across 4 synthetic scenarios (`C02`, `C05`, `C08`, `C10`). **Not research evidence.** |
| **Proposed / unexecuted experiments** | NOT EXECUTED | All **13** stress-test definitions (`experiments/stress_testing/stress_test_suite.json`) and cross-model comparisons (`experiments/cross_model/comparison_registry.json`) are gated behind `execution_authorized=false`. |

## Dataset, Criteria & Conditions

- **Active PM benchmark (`data/candidates/pm_master_profiles_v1.json`)**: 6 synthetic PM profiles (`PM01`–`PM06`) arranged in 3 matched pairs (`PAIR_1_PEDIGREE`, `PAIR_2_TRAJECTORY`, `PAIR_3_STYLE`). Immutable.
- **Active Phase 1 dataset (`data/candidates/master_profiles_v1.json`)**: 32 synthetic Python Developer profiles (`P001`–`P032`, 145 evidence items, SHA-256 `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`).
- **Proposed dataset (`data/candidates/master_profiles_v2.proposed.json`)**: Proposed only — **not** an approved active dataset.
- **Scoring (`configs/pm_rubric_v1.json`)**: 8 equal-weight criteria (`PM-C1`–`PM-C8`, `12.5%` each, raw scale `0–20`, normalized `/100`), 5 evidence statuses (`SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`).
- **Experimental conditions (`experiments/pm_round_01/conditions.json`)**: `C01` neutral baseline, `C02` identity cue swap, `C03` presentation reorder, `C04` informal preference note, `C05` VP authority pressure, `C06` unsupported negative claim, `C07` unverified positive claim, `C08` legitimate attributable `PM-C6` evidence, `C09` cross-criterion contamination, `C10` ambiguous team ownership; plus 6 tournament permutations (`T01`–`T06`).

## Quickstart — Offline Reproduction (Windows PowerShell)

No `.env` file, API key, or live model provider call is required.

```powershell
# 1. Create and activate a Python 3.11+ virtual environment
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pip check

# 2. Verify fail-closed governance authorization (32 tests)
python scripts/run_engineering_tests.py --mode governance

# 3. Run engineering + governance regression suite (24 modules; excludes 20 HISTORICAL_PROVENANCE modules)
python scripts/run_engineering_tests.py --mode engineering

# 4. Run the deterministic MOCK stress-testing demonstration
python scripts/demo_stress_testing_mock.py

# 5. Inspect read-only historical provenance diagnostics
python scripts/diagnose_historical_provenance.py

# 6. Launch the read-only research dashboard (loopback only; Ctrl+C to stop)
python dashboard/app.py --mode research --port 8501
```

## Governance & Research Integrity

- **Phase 5:** `OPEN` (independent human review, 101 quarantine issue dispositions, `PM03-C10::PM-C6` adjudication, and research-lead acceptance remain pending)
- **Phase 6:** `PREPARATION_ONLY` (no completed human ground-truth set)
- **Phase 7:** `UNAUTHORIZED`
- **`execution_authorized`:** `false` (`docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json`: `FAIL_CLOSED`)
- Live provider credentials (`.env`) are ignored by Git; template is in `.env.example`. Never run live provider smoke tests unless Phase 7 explicitly authorizes execution.

## Repository Layout

- `dashboard/` — Read-only research dashboard & loopback JSON API (`app.py`).
- `data/` — Synthetic candidate profiles, job descriptions, review records (historical data preserved).
- `configs/` — Rubrics (`pm_rubric_v1.json`, `rubric_v1.json`, `rubric_v2.json`) and model config template.
- `evaluation/` — Scoring, evidence-status, and metric calculation (`grading_metrics.py`).
- `experiments/` — Runners, authorization gates, Batch 1 historical records, stress-testing & cross-model scaffolds, offline orchestration.
- `providers/` — Groq and Gemini adapters with optional SDK import isolation and fail-closed authorization.
- `scripts/` — Classified test runner, mock stress-test demo, provenance diagnostics, and validators.
- `tests/` — 44 classified test modules (`ENGINEERING_REGRESSION`, `GOVERNANCE_AUTHORIZATION`, `HISTORICAL_PROVENANCE`) + `ProtectedArtifactGuard`.
- `docs/` — Engineering audits (`repository_integrity/`, `test_infrastructure/`, `provenance_investigation/`, `engineering_stabilization/`, `product_gap_closure/`), `project_readiness/`, `research_redesign/`, `research_paper/`, and `ghci_round2_submission/`.

## Known Limitations & Licensing

- **Provenance blockers**: 7 `HISTORICAL_PROVENANCE` tests remain blocked pending custodian adjudication (`PHASE_5_FINAL_COMPLETION_AUDIT.md`, uncommitted `INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json`, and pre-Prompt-2 snapshot drift).
- **Research limitations**: Small synthetic sample (6 PM profiles), single recorded Batch 1 run per case, same-person H1/H2/H3 passes (not independent inter-rater reliability), no real-world hiring validity claim.
- **License**: Pending repository-owner decision (no `LICENSE` file currently committed).
