# Data Source Mapping

| Dashboard section | Source |
|---|---|
| Execution totals | `experiments/pm_round_01/batch_01/executions.jsonl` |
| Eligible population | `docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv` |
| Human pass variability | `docs/research_redesign/phase_5/variability_analysis/THREE_PASS_RECORD_LEVEL_ANALYSIS.csv` |
| Criterion variability | `docs/research_redesign/phase_5/variability_analysis/CRITERION_VARIABILITY_ANALYSIS.csv` |
| Condition variability | `docs/research_redesign/phase_5/variability_analysis/CONDITION_VARIABILITY_ANALYSIS.csv` |
| Quarantine issues | `docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv` |
| Quarantine executions | `docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_EXECUTION_INDEX.csv` |
| Phase 7 status | `experiments/pm_phase7/config.proposed.v1.json` |

No dashboard view is a separate source of truth. It derives or indexes the listed files.
