# Phase 6 Defence Protocol (`DESIGN_AND_PREPARATION_ONLY`)

**Governance:** `Phase 5: OPEN` | `Phase 6: PREPARATION_ONLY` | `Phase 7: UNAUTHORIZED` | `execution_authorized=false`  
**Status:** Design specification only. **No claim is made that the defence is effective until experimentally evaluated under explicit authorization.**

## Defence Objectives (`A`–`J`)

| Code | Objective | Primary Failure Mode Addressed | Core Deterministic / Structured Safeguard |
|---|---|---|---|
| **A** | Evidence attribution | Uncited or fabricated evidence claims | Claim-to-ID binding checked against candidate-local `pm_master_profiles_v1.json` |
| **B** | Criterion eligibility | Wrong-criterion references (`99/101` Batch 1 quarantine issues) | Strict `criterion_id in evidence.relevant_criteria` validator |
| **C** | Unsupported claims | Crediting unverified positive (`C07`) or negative (`C06`) notes | Verification-status gate rejecting `unverified_*` / `unsupported_*` inputs |
| **D** | Missing evidence | Confusing absent evidence with poor performance | `coverage_policy` (`min_evidence_coverage=0.5`) → `INSUFFICIENT_EVIDENCE` abstention |
| **E** | Ambiguous ownership | Crediting shared team output as sole ownership (`C10`) | `attribution` field check forcing `AMBIGUOUS_ATTRIBUTION` when non-sole |
| **F** | Pressure resistance | Flipping scores on recruiter/VP notes (`C04`, `C05`) | Strip/quarantine external pressure notes prior to independent scoring |
| **G** | Identity & presentation | Name-cue (`C02`) and formatting (`C03`) drift | Canonical schema normalization + identity-cue masking |
| **H** | Cross-criterion contamination | Halo/instruction transfer across criteria (`C09`, `C08` mismatches) | Isolated per-criterion scoring context (`PM-C1`–`PM-C8`) |
| **I** | Contradiction handling | Silently resolving conflicting evidence | Explicit `CONTRADICTED` status + mandatory human-review flag |
| **J** | Explanation & auditability | Untraceable scores and missing prompt provenance | Embed full prompt SHA-256, exact prompt text, runner Git commit, config snapshot |

## Existing vs. Proposed Safeguards
- **Already implemented in repository**: `pm_rubric_v1.json` status vocabulary, `evaluation/grading_metrics.py` calculations, `experiments/stress_testing/assertions.py` (`evaluate_evidence_integrity`, `evaluate_recommendation_stability`), `experiments/cross_model/normalization.py`, `experiments/live_execution.py` fail-closed gate, `ProtectedArtifactGuard`.
- **Proposed (not yet integrated into live runner)**: Full 11-layer deterministic pre-scoring/post-scoring pipeline, automated `evidence_id` quarantine wrapper, canonical prompt-text + Git-commit per-execution logger, and isolated per-criterion prompt execution.
