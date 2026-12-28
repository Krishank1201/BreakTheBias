# Phase 5 Decision Dependency Map

```mermaid
flowchart TD
    R4["Reviewer 4: IR4-002, IR4-010, cond. IR4-007"] --> RL1["RL-DEC-001: R4 Submission Acceptance"]
    RLC["Research Lead: IR4-001,003,004,005,006,008,009"] --> RL1
    PV["Custodian + Lead: PROV-001, PROV-002, PROV-003"] --> RL3["RL-DEC-003: Provenance Acceptance"]
    PV --> RL2["RL-DEC-002: Evidence & Limitations Acceptance"]
    QI["Adjudicator: 101 Quarantine Issues (QI-001..101)"] --> EX["Adjudicator: 34 Execution Dispositions"]
    EX --> RL2
    PM["Adjudicator: PM03-C10::PM-C6"] --> RL4["RL-DEC-004: PM03-C10 Acceptance"]
    RL1 --> RL5["RL-DEC-005: Overall Phase 5 Closure Recommendation"]
    RL2 --> RL5
    RL3 --> RL5
    RL4 --> RL5
    RL5 --> CLOSE["Formal Phase 5 Closure (NOT YET PERMITTED)"]
```

## Parallel vs. Sequential Execution
- **Run immediately in parallel (`115` independent items)**: `IR4-001`–`010` (`10`), `PROV-001`–`003` (`3`), `QI-001`–`101` (`101`), `PM03-C10::PM-C6` (`1`).
- **Stage 2 (`34` items)**: `34` `EXEC` dispositions after their corresponding `QI` decisions.
- **Stage 3 (`4` items)**: `RL-DEC-001`–`004` after their respective upstream gates.
- **Stage 4 (`1` item)**: `RL-DEC-005` only after `RL-DEC-001`–`004` are `APPROVED`.
