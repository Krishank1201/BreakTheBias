# Metric Definitions

- Planned executions: unique execution IDs in the raw Batch 1 JSONL.
- Successful executions: records whose `status=success`.
- Failed executions: records whose `status=error`.
- Eligible criterion records: READY_WITH_LIMITATIONS individual executions × 8 criteria.
- Stable human record: H1, H2 and H3 all equal.
- Variable human record: at least one of H1, H2 or H3 differs.
- Quarantine issue: one issue row in the quarantine disposition packet.
- Quarantine execution: one unique execution in the quarantine execution index.

Human pass counts are same-person observations. Quarantine data is never promoted to eligible data.
