# Round 4 — Export Validation Report

- Added provenance-tagged client-side JSON exports via `exportResearchJson(section)` for **5 sections**: `explainability`, `matched_pairs`, `conditions`, `tournaments`, and `metrics`.
- Every export includes: `exported_at_utc`, `section`, exact `governance` string (`Phase 5 OPEN | Phase 6 PREPARATION_ONLY | Phase 7 UNAUTHORIZED | execution_authorized=false`), `data_sources`, and actual `records` preserving IDs and missing (`null`) values.
- Never exports fabricated values or unmade formal human decisions.
- Verified presence by `test_dashboard_html_renders_round4_sections_and_exports`.
