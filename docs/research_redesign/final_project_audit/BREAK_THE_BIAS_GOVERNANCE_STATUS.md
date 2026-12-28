# Break the Bias — Governance Status

## Current Authorization Flags (Verified Directly From Disk)
- **`Phase 5`**: **`OPEN`** (`PHASE_5_FINAL_COMPLETION_STATUS.json`: `0 / 152` completed, `152 PENDING`; `decision_intake/`: `0 / 154` responses received, `154 PENDING`)
- **`Phase 6`**: **`PREPARATION_ONLY`** (`10 / 10` prerequisites `PRQ-A`–`PRQ-J` blocking)
- **`Phase 7`**: **`UNAUTHORIZED`**
- **`execution_authorized`**: **`false`** (`docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json`: `status = "FAIL_CLOSED"`)

## Prohibited Actions (Active)
- Executing live research experiments or calling external LLM providers for research runs.
- Generating or fabricating empirical results, human approvals, reviewer qualifications, or signatures.
- Modifying historical Batch 1 outputs, completed reviewer submissions (including Reviewer 4's locked 200-row CSV), or protected historical hashes.
- Converting technical reconstruction proposals or mock demos into accepted research evidence.
- Committing/pushing without repository-owner review.

## Conditions Required for Future Authorization
1. Formal Phase 5 closure (`RL-DEC-005 = ACCEPT` backed by verified human evidence across all 154 items).
2. Phase 6 independent qualified code review, ablation reconciliation (`PRQ-F`), frozen prompt/model manifests (`PRQ-G`/`PRQ-I`), and explicit written authorization updating `EXPERIMENT_EXECUTION_GATE.json`.
3. Separate written Phase 7 authorization after Phase 6 controlled validation completes.
