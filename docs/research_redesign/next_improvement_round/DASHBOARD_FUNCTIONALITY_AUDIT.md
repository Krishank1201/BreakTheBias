# Break the Bias — Dashboard Functionality Audit

| Section | Sidebar Link | Real Backend / Data Source | Empty & Error States | Status |
|---|---|---|---|---|
| Overview KPIs | `#overview` | `load_research_dashboard_state()` | Displays exact counts | **VERIFIED** |
| Candidate Workspace | `#candidate-evaluation` | `candidate_profiles` (`PM01`–`PM06`) + Batch 1 executions | Search/filter empty-state boxes | **VERIFIED** |
| Offline Human Evaluation | `#offline-evaluator` | `/api/evaluation/catalog`, `candidate`, `evidence`, `validate-claims`, `submit`, `save` | Inline JSON error & step-state cues | **VERIFIED** |
| Saved Evaluations & Comparison | `#saved-evaluations` | `/api/evaluation/saved`, `/api/evaluation/compare` | Empty-store state & validation messages | **VERIFIED** |
| Evidence Explorer | `#evidence-explorer` | Candidate evidence arrays + attribution/verification | Search/filter empty-state boxes | **VERIFIED** |
| Research Insights | `#research-analytics` | Execution status, criterion variability, `H1/H2/H3`, quarantine forensics | Graceful empty bar state | **VERIFIED** |
| Stress Testing | `#stress-testing` | `13` unexecuted stress-test definitions | Explicitly labeled `NOT_EXECUTED` | **VERIFIED** |
| Cross-Model | `#cross-model` | Model registry + proposed comparisons | Explicitly states none executed | **VERIFIED** |
| System / Governance | `#orchestration` | Workflow registry (`BLOCKED`, `execution_authorized: false`) | Explicit fail-closed status | **VERIFIED** |
| Audit Logs & Provenance | `#provenance` | Provenance table + `/api/filter` execution explorer | Catch handler shows friendly message | **VERIFIED** |

## Verification Confirmations
- No dead buttons or empty placeholder pages exposed.
- No hardcoded fake evaluation outputs in production views.
- Missing evidence is never silently converted to zero.
- Technical evidence existence is clearly distinguished from substantive sufficiency.
