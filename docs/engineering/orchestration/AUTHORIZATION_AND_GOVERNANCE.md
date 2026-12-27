# Authorization and Governance

The orchestrator calls the existing Phase 7 readiness function. Any missing phase prerequisites or absent execution authorization leaves a workflow BLOCKED.

The orchestrator cannot set `execution_authorized=true`, choose another authorization mechanism or bypass provider pinning.
