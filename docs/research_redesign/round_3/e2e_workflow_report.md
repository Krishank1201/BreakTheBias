# Round 3 — End-to-End Browser Workflow Report (Real Loopback HTTP + CDP)

> **Server**: `http://127.0.0.1:56970` (`_research_dashboard_handler` with `LocalEvaluationStore` redirected to an isolated temporary directory so repository `data/local_evaluations/` stays untouched).  
> **Browser**: Google Chrome headless via Chrome DevTools Protocol (`dsf=1`).  
> **Raw Output**: `docs/research_redesign/round_3/e2e_results.json`

## 1. 12-Step Workflow Verification

| Step | Action | Measured Result | Status |
|---:|---|---|---|
| 1 | Open dashboard via real loopback HTTP (`GET /`) | `Break the Bias — Unified Research Platform` (`200`) | **PASS** |
| 2 | Navigate to Candidates | Topbar title updated to `Candidates` | **PASS** |
| 3 | Select existing synthetic candidate (`PM01`) | `step3_candidate_loaded: true` (`GET /api/evaluation/candidate?candidate_id=PM01` → `200`) | **PASS** |
| 4 | Inspect candidate evidence | `4` evidence rows (`GET /api/evaluation/evidence?candidate_id=PM01` → `200`) | **PASS** |
| 5 | Validate 7 claims (`PM-C1..PM-C7`) via real backend | `7 / 7` `CLAIMS_VALIDATED` (`POST /api/evaluation/validate-claims` → `200`) | **PASS** |
| 6 | Submit 8-criterion evaluation (`PM-C8` intentionally `INSUFFICIENT_EVIDENCE` / `null`) | `COMPLETED_OFFLINE` (`POST /api/evaluation/submit` → `200`) | **PASS** |
| 7 | Verify governance flag in response | `execution_authorized: false` | **PASS** |
| 8 | Verify eight criterion-level results | `8` criteria returned (`PM-C1..PM-C8`) | **PASS** |
| 9 | Verify missing evidence not converted to zero | `PM-C8` `raw_score === null` (`true`) | **PASS** |
| 10 | Verify recommendation & save availability | `recommendation: "HUMAN_REVIEW"`, `#eval-save` visible (`true`) | **PASS** |
| 11 | Save locally & check saved history table | `POST /api/evaluation/save` → `201`; `1` row rendered (`temp_store_files: 1`) | **PASS** |
| 12 | Refresh browser (`Page.reload`) & verify persistence | `GET /api/evaluation/saved` → `200`; `1` row persisted after reload | **PASS** |

## 2. Fail-Closed Negative Test (Prior Run)
- Submitting `PM-C2..PM-C7` without validated claims returned HTTP **`422`** (`VALIDATION_FAILED`, `overall_recommendation: null`, `#eval-save` kept hidden, `temp_store_files: 0`).

## 3. HTTP Requests & Diagnostics
- `20` HTTP requests logged (`GET /`, `/api/evaluation/catalog`, `/api/evaluation/saved`, `/api/evaluation/evidence`, `/api/evaluation/candidate`, `7× POST /api/evaluation/validate-claims`, `POST /api/evaluation/submit` → `200`, `POST /api/evaluation/save` → `201`, reload `GET`s → `200`).
- **Unhandled JS Exceptions**: **`0`** (`js_exceptions: []`).
- **Console Errors**: Only benign `/favicon.ico` `404`.

## 4. Captured & Visually Inspected Screenshots
- `screenshots/e2e_evaluation_result_1440x900.png` — visually inspected, **PASS**.
- `screenshots/e2e_saved_history_1440x900.png` — visually inspected, **PASS** (shows real UUID, `PM01`, `HUMAN_REVIEW`, `61.88`, `0.875`, `Verified`).
- `screenshots/mobile_a11y_44px_390x844.png` — visually inspected, **PASS** (`44×44` toggle and `44px` primary button, zero overflow).
