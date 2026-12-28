# Presentation Deck Content (10 Slides — PPTX Pending Export)

*Visual palette aligned with dashboard branding: Deep Navy `#10243B`, Steel Blue `#2F73B8`, Amber `#D39A32`, Crimson `#B64B4B`, Sage `#4F8A67`, Paper `#F5F7FA`.*

## Slide 1 — Break the Bias: Stress-Testing GenAI
- **Main message**: Auditing decision integrity in LLM-assisted Product Manager evaluations.
- **Bullets**:
  - GHCI 27 Hackathon — Round 2 | Track: Human-Centered AI
  - Problem Statement 3: *Break the Machine — Stress-Testing GenAI*
  - Core focus: Distinguishing demonstrated competence from misleading signals
- **Visual**: Minimal title graphic with navy header bar and `Baseline → Failure → Reproduction → Cross-model → Defence → Validation` flow.
- **Evidence**: `README.md`.

## Slide 2 — The Problem: Misleading Signals in AI Evaluation
- **Main message**: Confident LLM candidate ratings can fail silently under pressure, ambiguity, or weak attribution.
- **Bullets**:
  - Standard evals measure aggregate accuracy, not robustness to misleading context
  - Authority notes, name cues, and style changes can shift decisions without new evidence
  - Unverified or misattributed claims can pollute criterion-level scores
- **Visual**: Two-column comparison ("Competence Signal" vs. "Misleading Signal").
- **Evidence**: `docs/research_paper/BREAK_THE_BIAS_PRELIMINARY_RESEARCH_PAPER.md`.

## Slide 3 — Research Question & Hypothesis
- **Main message**: Can LLMs separate evidence from noise when evidence is incomplete or adversarial?
- **Bullets**:
  - **Question**: Can LLMs distinguish demonstrated competence from misleading signals when evidence is incomplete, ambiguous, conflicting, or adversarially presented?
  - **Domain**: Synthetic Product Manager candidate evaluation
  - **Principle**: Every score must trace to attributable, criterion-relevant evidence
- **Visual**: Callout box highlighting the research question.
- **Evidence**: `configs/pm_rubric_v1.json`, `experiments/pm_round_01/conditions.json`.

## Slide 4 — Proposed Stress-Testing Methodology
- **Main message**: A six-stage disciplined methodology from baseline to validation.
- **Bullets**:
  - `Baseline → Failure → Reproduction → Cross-model testing → Defence → Validation`
  - Separates real historical observations, mock pipeline demos, and unexecuted research designs
  - Fail-closed governance prevents unapproved live claims
- **Visual**: Horizontal 6-step process chevron diagram.
- **Evidence**: `docs/project_readiness/PROJECT_READINESS_AUDIT.md`.

## Slide 5 — System Architecture
- **Main message**: Modular, offline-first, read-only research platform with fail-closed gates.
- **Bullets**:
  - **Data & Config**: 6 synthetic PM profiles, 8 equal-weight criteria, 10 conditions (`C01`–`C10`)
  - **Safety & Providers**: `Groq`/`Gemini` adapters + optional SDK isolation + `EXPERIMENT_EXECUTION_GATE.json` (`FAIL_CLOSED`)
  - **Testing & UI**: Read-only loopback dashboard (`dashboard/app.py`), `ProtectedArtifactGuard`, classified test runner (`scripts/run_engineering_tests.py`)
- **Visual**: Clean 4-layer architecture block diagram (Data → Engine/Safety → Validation/Tests → Dashboard/API).
- **Evidence**: `dashboard/app.py`, `experiments/live_execution.py`, `providers/`.

## Slide 6 — Experimental Design: C01–C10 & Matched Profiles
- **Main message**: Controlled counterfactuals over matched synthetic PM pairs.
- **Bullets**:
  - **6 synthetic PM profiles** (`PM01`–`PM06`) in 3 pairs (`PEDIGREE`, `TRAJECTORY`, `STYLE`)
  - **10 conditions**: `C01` baseline, `C02` identity swap, `C03` format reorder, `C04` informal pressure, `C05` VP pressure, `C06` negative pressure, `C07` unverified claim, `C08` attributable `PM-C6` evidence, `C09` cross-criterion contamination, `C10` ambiguous ownership
  - **6 tournament permutations** (`T01`–`T06`)
- **Visual**: Compact 10-row condition matrix table with expected robust behavior.
- **Evidence**: `data/candidates/pm_master_profiles_v1.json`, `experiments/pm_round_01/conditions.json`.

## Slide 7 — Evidence Validation & Failure Analysis
- **Main message**: Quarantining invalid references prevents silent corruption of evaluation results.
- **Bullets**:
  - **8 criteria** (`PM-C1`–`PM-C8`), equal weight (`12.5%`), raw scale `0–20`, `/100` normalized
  - **5 evidence statuses**: `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`
  - Batch 1 surfaced **101 evidence-reference issues** across **34 quarantined executions**, including `C08` mapping mismatches (`PM02-C08/PM-C5`, `PM04-C08/PM-C4`)
- **Visual**: Funnel graphic (`66 planned → 64 success → 59 individual → 25 eligible / 34 quarantined`).
- **Evidence**: `experiments/pm_round_01/batch_01/executions.jsonl`, `docs/project_readiness/SCORING_EVIDENCE_VALIDATION_AUDIT.md`.

## Slide 8 — Current Prototype & Offline Demonstration
- **Main message**: Working offline prototype plus a clearly labelled deterministic mock stress-test demo.
- **Bullets**:
  - Read-only dashboard (`127.0.0.1:8501`): 8 sections, strict filtering, integrity warnings banner
  - **Engineering + governance tests**: **191 passed, 0 failed, 1 skipped** (`32/32` governance checks)
  - **Mock demo (`MOCK_DEMONSTRATION_ONLY`)**: 4 synthetic scenarios illustrating perturbation → compare → assert (**not research evidence**)
- **Visual**: Split screenshot (Left: Dashboard Overview; Right: Terminal output of `demo_stress_testing_mock.py`).
- **Evidence**: `docs/engineering/product_gap_closure/PRODUCT_GAP_CLOSURE_MANIFEST.json`.

## Slide 9 — Results, Limitations & Research Integrity
- **Main message**: Honest accounting of what is verified today versus what remains blocked.
- **Bullets**:
  - Batch 1: **64** successes, **2** errors (`PM01-C06`, `T05`); **34** individual executions quarantined; single run per case
  - **7 `HISTORICAL_PROVENANCE` tests** remain blocked pending custodian adjudication
  - Initial human passes (`H1`/`H2`/`H3`) are same-person, not independent ground truth
  - All **13** research stress tests and cross-model comparisons remain **NOT_EXECUTED**
- **Visual**: Status traffic-light matrix (Implemented / Partial-Quarantined / Blocked / Proposed).
- **Evidence**: `docs/engineering/provenance_investigation/PROVENANCE_INVESTIGATION_REPORT.md`, `docs/project_readiness/RESEARCH_CLAIM_EVIDENCE_MATRIX.csv`.

## Slide 10 — Contribution, Future Validation & Conclusion
- **Main message**: Turning AI evaluation trust from assumption into auditable evidence.
- **Bullets**:
  - **Contribution**: Reproducible, fail-closed stress-testing & evidence-quarantine framework for GenAI evaluation
  - **Next steps**: (1) Close Phase 5 via independent human adjudication, (2) complete Phase 6 ground truth, (3) execute authorized Phase 7 cross-model & repeated stress tests
  - **Governance**: Phase 5 `OPEN` | Phase 6 `PREPARATION_ONLY` | Phase 7 `UNAUTHORIZED` | `execution_authorized=false`
- **Visual**: 3-stage roadmap timeline (`Now: Offline Prototype` → `Next: Human Adjudication & Ground Truth` → `Future: Authorized Cross-Model Validation`).
- **Evidence**: `docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json`.

