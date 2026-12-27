# Final System Architecture

## Data and control flow

```text
Candidate profiles + rubric + conditions
                  |
        PM runner / validators --------------------> provider adapters
                  |                                   (live path exists)
                  v
        JSONL execution records
                  |
         reproducibility helpers
                  |
   research data loader + analytics
                  |
     stdlib read-only HTTP dashboard
       |          |          |          |
 candidate    stress      cross-model  orchestration
 and evidence definitions registry     registry/plan
       \          |          |          /
          eight-section browser UI
```

## Package responsibilities

- `experiments/pm_runner.py`: prompt creation, PM run execution, retry/checkpoint handling, and JSONL outputs.
- `providers/`: Groq and Gemini adapters and credential configuration.
- `experiments/reproducibility.py`: canonical hashes, prompt snapshots, run manifests, repeat identifiers, and verification.
- `experiments/stress_testing/`: test definitions, controlled perturbations, assertions, offline execution, and summaries.
- `experiments/cross_model/`: credential-free registry, standardized request, normalization, comparison metrics, and provenance.
- `experiments/orchestration/`: workflow state, planning, scheduling abstractions, checkpoints, recovery, aggregation, and audit state.
- `experiments/phase7_engineering.py`: Phase 7 validation and fail-closed readiness gate.
- `dashboard/app.py`: one stdlib HTTP server with separate legacy and research modes, research JSON APIs, and the eight-section interface.

## Integration caveats

1. Orchestration planning calls the Phase 7 readiness gate and remains blocked in the checked-in configuration.
2. `run_pm_live` has its own default live-provider construction path and does not call the Phase 7 gate. This is a critical control-flow gap.
3. Stress and cross-model registries are proposals only; no model outputs or stress observations exist from those engines.
4. The research dashboard serializes the read-only research state in its page payload; it is intended for local use, not an authenticated multi-user deployment.
5. Legacy dashboard rendering/export paths coexist with the research dashboard. They serve distinct experiment/legacy views but increase maintenance surface.
6. Historical Batch 1 records do not have the same provenance completeness as newly generated reproducibility snapshots.

## Dependencies and structure

- Python project declares its runtime dependencies in `pyproject.toml`; `pip check` passed.
- All Python source compiled and core subsystem imports succeeded.
- Static import graph scan found 110 Python modules and no internal import cycles.
- No separate frontend package/build/lint configuration exists; browser code is embedded in the Python dashboard.
