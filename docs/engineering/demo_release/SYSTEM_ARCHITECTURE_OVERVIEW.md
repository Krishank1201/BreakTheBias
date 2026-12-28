# System Architecture Overview

## Components and data flow

```text
Synthetic PM profiles + rubric + conditions
              |
      PM preparation / scoring
              |
  existing execution JSONL and review records
              |
  read-only data loader + integrity/eligibility filters
              |
  stdlib HTTP server (loopback only; GET-only)
              |
  eight-section browser dashboard

Stress definitions -----> NOT_EXECUTED registry -----\
Cross-model registry ---> PROPOSED_NOT_EXECUTED ------+--> dashboard
Workflow registry ------> OFFLINE_ONLY / BLOCKED -----/
Prompt snapshots + hashes -> reproducibility verifier -> provenance view

Any live runner/provider attempt --> shared Phase 7 gate --> denied in current state
```

## Responsibilities

- `dashboard/app.py`: aggregates repository-backed data, renders the overview and seven additional sections, serves validated read-only APIs, and binds only to loopback.
- `data/candidates/pm_master_profiles_v1.json`: six synthetic PM profiles and their synthetic evidence.
- `configs/pm_rubric_v1.json` and `experiments/pm_round_01/conditions.json`: criterion/condition definitions.
- `experiments/pm_runner.py` and `experiments/baseline_runner.py`: evaluation preparation, validation/scoring, live-runner paths, retry/resume and append-only execution records. Live attempts are subject to the shared gate.
- `providers/`: Groq/Gemini adapters. Provider configuration and construction occur only after authorization; adapters re-check before an attempt.
- `experiments/live_execution.py` and `experiments/phase7_engineering.py`: shared fail-closed authorization and blocked-attempt audit handling. Current readiness is false.
- `experiments/stress_testing/`: definitions and offline fixture tooling; persisted suite has 13 `NOT_EXECUTED` definitions.
- `experiments/cross_model/`: model/comparison registry; status is `PROPOSED_NOT_EXECUTED`, with no comparison records/results.
- `experiments/orchestration/`: five offline workflow types, all blocked and provider calls disabled.
- `experiments/reproducibility.py` and `scripts/verify_reproducibility.py`: future-run manifests, hashes, prompt archives, redaction, and verification. Historical Batch 1 records remain partial.
- Phase 5 review/quarantine files: historical eligible and quarantined records are loaded separately; the dashboard excludes quarantine records from eligible analysis.

## Trust and status boundaries

The dashboard displays pre-existing records; it does not call evaluation providers. Candidate/evidence profiles are synthetic. Existing execution records are historical. The stress and cross-model registries are definitions/proposals, not executed results. `HASH_PRESENT_NOT_VERIFIED` is not a verified provenance claim.

The service has no authentication and must not be exposed outside loopback. Phase 5 remains `OPEN`; Phase 6 remains `PREPARATION_ONLY`; Phase 7 remains unauthorized; `execution_authorized=false`.

Earlier architecture notes in `docs/engineering/final_audit/SYSTEM_ARCHITECTURE_FINAL.md` describe the pre-remediation authorization gap. Current runner/provider guards and their regression tests are documented in `../final_security_audit/AUTHORIZATION_PATH_AUDIT.md`; the earlier audit artifact is preserved as historical context.
