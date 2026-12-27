# Orchestration Architecture

The orchestration package is an offline workflow state machine composed of:

- workflow registry;
- state-transition validator;
- execution planner;
- checkpoint/recovery layer;
- result aggregator;
- dashboard state adapter;
- authorization integration.

No orchestration method can execute a provider call.
