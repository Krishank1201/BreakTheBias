# GHCI Round 2 Demo Storyboard (Target: 4m 15s)

| Timestamp | Scene | On-Screen Visual | Key Message | Integrity Label |
|---|---|---|---|---|
| 0:00–0:30 | A. The Problem | Title slide / Slide 2 | Confident LLM candidate ratings can silently rely on authority pressure, style cues, or weak attribution. | Framing |
| 0:30–1:05 | B. The Approach | Slide 4 & 6 (`C01`–`C10` matrix) | Break the Bias applies controlled counterfactuals and checks evidence traceability rather than trusting raw scores. | Methodology |
| 1:05–1:55 | C. Working Prototype | Live offline dashboard (`http://127.0.0.1:8501`) | Explore 6 synthetic PM profiles (`PM01`–`PM06`), 8 criteria (`PM-C1`–`PM-C8`), evidence explorer, and `/api/filter?candidate=PM01`. | IMPLEMENTED OFFLINE |
| 1:55–2:40 | D. Historical Failure Analysis | Dashboard `#overview` & `#research-analytics` | Show real Batch 1 record counts: 66 planned, 64 success, 2 error, 25 eligible (200 rows), **34 quarantined (101 issues)**, plus `integrity_warnings` banner. | HISTORICAL BATCH 1 (LIMITATIONS VISIBLE) |
| 2:40–3:25 | E. Deterministic Mock Demo | PowerShell running `python scripts/demo_stress_testing_mock.py` | Show `MOCK-DEMO-02` (`C05` VP pressure flip caught as `FAIL`) and `MOCK-DEMO-03` (`C08` attributable `PM-C6` evidence passes integrity). | **MOCK DEMONSTRATION ONLY** |
| 3:25–3:55 | F. Governance & Fail-Closed Safety | PowerShell running `python scripts/run_engineering_tests.py --mode governance` + `diagnose_historical_provenance.py` | 32/32 governance checks pass; `execution_authorized=false`; 3 historical provenance blockers surfaced honestly as `INDETERMINATE`. | FAIL-CLOSED GOVERNANCE |
| 3:55–4:15 | G. Contribution & Next Steps | Slide 10 | Auditable stress-testing infrastructure ready for Phase 5 closure, Phase 6 human ground truth, and authorized Phase 7 cross-model testing. | Roadmap |

