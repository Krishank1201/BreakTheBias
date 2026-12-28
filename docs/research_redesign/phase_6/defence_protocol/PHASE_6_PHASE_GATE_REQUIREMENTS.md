# Phase 6 Gate Requirements

Execution of Phase 6 defence experiments is **`NOT_AUTHORIZED`** (`Phase 6: PREPARATION_ONLY`). All of the following gates must pass first:

1. **Formal Phase 5 Closure**: All 154 tracking items in `phase_5/final_closure_readiness/` resolved with verified human evidence and `RL-DEC-005 = ACCEPT`.
2. **Phase 6 Human Ground Truth**: Independent Reviewer 1 & 2 blind packets completed and adjudicated under `docs/research_redesign/phase_6/preparation/`.
3. **Defence Implementation Review**: All layers in `PHASE_6_IMPLEMENTATION_ROADMAP.md` implemented and verified offline with mocked providers.
4. **Explicit Execution Authorization**: `EXPERIMENT_EXECUTION_GATE.json` updated by accountable research lead (separate from engineering tests).
5. **Pre-Run Provenance Freeze**: Exact model IDs, temperatures, `prompt_text` templates, and Git commit SHA locked before any API call.
