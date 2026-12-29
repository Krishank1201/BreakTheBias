# Break the Bias — Pre-Implementation Audit

> **Branch / Baseline Commit**: `main` @ `893685c` (`docs(phase5): add consolidated 101-issue advisory reviews`)  
> **Prior Feature Commit**: `fb9d71f` (`feat: add offline candidate evaluation and Phase 5 review workspace`)  
> **Governance**: `Phase 5: OPEN` | `Phase 6: PREPARATION_ONLY` | `Phase 7: UNAUTHORIZED` | `execution_authorized=false` | `EXPERIMENT_EXECUTION_GATE.json=FAIL_CLOSED`

## 1. Existing Dashboard Capabilities (`dashboard/app.py`, 1,735 lines)
- **Read-only analytics & state loading**: `load_research_dashboard_state(repo_root)` loads Batch 1 executions, criterion variability, human review variability (`H1/H2/H3`), quarantine forensics (`101` issues / `34` executions), `13` unexecuted stress-test definitions (`NOT_EXECUTED`), cross-model registry/comparisons, orchestration workflows (`BLOCKED`), six active synthetic PM profiles (`PM01`–`PM06`), and execution provenance hashes.
- **Interactive filtering**: `/api/filter` with query params (`candidate`, `condition`, `status`, `search`).
- **Offline candidate evaluation integration** (wired to existing backend services, zero duplication):
  - `experiments/offline_candidate_evaluation.py` (557 lines)
  - `experiments/local_evaluation_store.py` (177 lines)
  - Routes: `/api/evaluation/catalog`, `/api/evaluation/candidate`, `/api/evaluation/evidence`, `/api/evaluation/validate-claims`, `/api/evaluation/submit`, `/api/evaluation/save`, `/api/evaluation/saved`, `/api/evaluation/compare`.
- **Legacy experiment view**: `render_html(snapshot)` + `/export/*` routes.

## 2. Existing Evaluation & Validation Subsystems (Preserved Untouched)
- `experiments/defence/` — 11-layer offline defence implementation (`DEF-001`–`DEF-006` fixed).
- `experiments/final_validation/` — Offline validation pipeline, 10 metrics, assumption-guarded stats.
- `docs/research_redesign/phase_5/advisory_reviews/` — Committed at `893685c`, `11/11` validation checks passing.

## 3. Functional Gaps & Integration Review
- **No missing backend evaluation engine**: All 9 offline evaluation steps already work via existing `/api/evaluation/*` endpoints.
- **Advisory quality audit gap**: The 101-issue advisory package validates structural consistency and mapping alignment, but lacks an independent **research-quality audit** evaluating relevance, attribution, outcome sufficiency, rubric alignment, reasoning quality, limitations, and caution across all 101 issues.

## 4. UI / UX Problems Identified in Current Dashboard
- Light navy/white stylesheet (`#10243b` / `#f5f7fa`) looks like a basic prototype rather than a modern AI research & evaluation platform.
- Flat horizontal `<nav class="tabs">` wraps awkwardly with no sidebar hierarchy, active state indicator, icons, or collapsible navigation.
- No sticky topbar showing current section title/breadcrumb and live governance status pill.
- KPI cards, tables, `<details>`, forms, `<pre>` outputs, and warning pills use minimal unstyled borders and default browser controls.
- No visual status badge system distinguishing `SUPPORTED`, `PARTIALLY_SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT_EVIDENCE`, `AMBIGUOUS_ATTRIBUTION`, `NOT_EXECUTED`, `PENDING`, and `RETAIN_QUARANTINE`.
- No semantic empty states or polished table hover/scrollbar treatment; horizontal scroll containers lack dark styling.
- Workflow progress `<ol>` lacks visual step cards and state highlighting.
- `render_html()` legacy dashboard uses plain `font-family:sans-serif` with unstyled `#ccc` tables.

## 5. Protected Files & Baseline Checks
- `docs/research_redesign/phase_5/advisory_reviews/` — read-only (no edits).
- `docs/research_redesign/phase_5/PHASE_5_EMERGENCY_COMPLETION_WORKSPACE/QUARANTINE_ISSUE_DECISION_FORM.csv` — untouched and blank.
- `docs/engineering/provenance_investigation/PROTECTED_ARTIFACT_HASH_BASELINE.json` — untouched (`18/18` historical research artifacts + Reviewer 4 submission unchanged).
- Governance flags verified unchanged (`FAIL_CLOSED`, `execution_authorized=false`, `OPEN` / `PREPARATION_ONLY` / `UNAUTHORIZED`).
- Baseline test run (`task-857`): `scripts/run_engineering_tests.py --mode engineering` and `--mode governance` (results recorded in `REGRESSION_TEST_REPORT.md`).
