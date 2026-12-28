# Phase 5 Closure Requirements

Phase 5 may legitimately close **only** after all five minimum requirements are satisfied by accountable human records (never automated):

1. **`P5-MIN-001` — Reviewer 4 Verification & Acceptance (`B-001`)**:
   - Do **not** ask Reviewer 4 to repeat their completed 200-row review.
   - Obtain minimal missing items: `IR4-002` (qualification/experience summary), `IR4-010` (confidentiality acknowledgement), targeted team-relationship disclosure if applicable (`IR4-007`), and research-lead confirmation of `IR4-001`, `IR4-003`, `IR4-004`, `IR4-005`, `IR4-006`, `IR4-008`, `IR4-009`.
2. **`P5-MIN-002` — `PM03-C10::PM-C6` Formal Adjudication (`B-002`)**:
   - Attributable human adjudicator decision, rationale, evidence references, and explicit limitation statement.
3. **`P5-MIN-003` — Quarantine Dispositions (`B-003`)**:
   - Human disposition for all **101** issues (`99` wrong-criterion + `2` C08 invalid transformed references) and all **34** execution decisions (`16` `REQUIRES_HUMAN_REVIEW`, `18` `RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS`). Any recovery must be additive and never mutate raw Batch 1 output.
4. **`P5-MIN-004` — Provenance Exception Disposition (`B-004`)**:
   - Explicit custodian/research-lead decision on `PROV-001` (`e5ed00f1...` vs `531d8f51...`), `PROV-002` (`10d5e58e...` / `1f7478f0...` / `417778c2...`), and `PROV-003` (missing per-execution runtime binding for Batch 1).
5. **`P5-MIN-005` — Final Research-Lead Acceptance (`B-005`)**:
   - Signed, exact-artifact-hash-bound acceptance form (`PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md`) after `B-001`–`B-004` are resolved or formally excepted.
