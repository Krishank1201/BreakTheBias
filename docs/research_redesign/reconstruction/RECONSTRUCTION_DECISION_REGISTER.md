# Phase 5/6 Reconstruction Decision Register

**Status:** Reconstruction register, not a recovered historical record. No decision below authorizes Phase 7 or claims Phase 5/6 completion.

| ID | Classification | Point | Evidence / rationale | Decision or action needed |
|---|---|---|---|---|
| R1 | Verified existing requirement | Central PM question concerns competence versus familiar proxies under ambiguity, incomplete evidence and adversarial pressure. | `docs/research_redesign/PHASE_1_RESEARCH_DESIGN.md` | Use as context; confirm it remains current before approving later phases. |
| R2 | Verified existing requirement | Six PM candidates, eight equal-weight criteria, C01–C10 and six tournament permutations are defined in surviving design/assets. | Phase 1 design; `configs/pm_rubric_v1.json`; `experiments/pm_round_01/conditions.json`, `tournament_spec.json` | Bind future analyses/references to exact hashes. |
| R3 | Verified existing requirement | Batch 1 reports 66 planned, 64 successful and two errors; failed IDs are PM01-C06 and T05. | `batch_01_summary.json`, `batch_01_validation_report.json`, Batch 1 report | Independently validate raw records before forensic coding. |
| R4 | Verified existing requirement | Handbook requires independent blinded criterion-level PM review, 0–20/null, status, evidence IDs and rationale; gap >3 or status disagreement triggers adjudication with rationale. | `PM_REVIEWER_HANDBOOK.md` | Enforce in Phase 6. |
| R5 | Verified existing requirement | Current PM Python-candidate reviewer file is marked AI-assisted provisional; second reviewer and adjudication pending. | `data/annotations/reviewer_01.json` | Exclude from independent PM truth; do not relabel. |
| R6 | Verified existing requirement | Current Phase 7 config is proposed, prereqs missing/unauthenticated, unauthorized, results unavailable. | `config.proposed.v1.json` | Preserve blocked state. |
| R7 | Verified existing requirement | A3 implementation requires a source record and checks a caller-provided `authenticated` boolean plus source fields. | `phase7_engineering.py::_validate_independent_source` | Treat as input-shape guard only, not authentication proof. |
| R8 | Verified existing requirement | Phase 7 output validator validates model-output structure but not a human reference set. | `phase7_engineering.py::validate_phase7_assessment` | Add separate reference validation only after requirements approval. |
| P1 | Newly proposed requirement | Phase 5 must inventory/hash inputs, analyze all valid candidate-condition-criterion outputs and keep errors/tournament separate. | Reconstructed Phase 5 spec; grounded in manifest/design | Review and approve scope. |
| P2 | Newly proposed requirement | Phase 5 findings need record-level citations, counterexamples, uncertainty classification and bounded repeated-pattern language. | Prevent overclaiming from single observations | Define/approve replication threshold and independent coding method. |
| P3 | Newly proposed requirement | Phase 5 A3 source authentication needs checkable provenance/custody and an approval record; boolean flags are insufficient. | Current code trusts `authenticated: true` | Name authorized source verifier and acceptable source classes. |
| P4 | Newly proposed requirement | Phase 6 has at least two distinct human reviewers per each of 36 PM candidate-criterion cells, with blinding attestations and preserved originals. | Handbook invokes R1/R2; count and audit details are additions | Approve reviewer number, qualifications and process. |
| P5 | Newly proposed requirement | Final reference construction, agreement reporting, hash binding and immutable audit trail need explicit rules. | Handbook leaves these partly unspecified | Ratify aggregation and agreement methods before annotation. |
| P6 | Newly proposed requirement | Keep the Phase 7 design config non-authorizing; separately validate a signed/bound authorization at execution entry. | Safe resolution of current inconsistency | Review architecture; do not activate in this task. |
| P7 | Newly proposed requirement | Treat A0–A3 conclusions as case-level diagnostic unless the design adds justified coverage/replication; predefine estimands/failure criteria. | PM05 and two repetitions are narrow | Decide scope and thresholds before approval. |
| U1 | Unresolved question | What were the original Phase 5 and Phase 6 purposes, phase boundaries and approval authorities? | Missing historical documents; surviving files do not define them | Recover from authorized project records or explicitly ratify this reconstruction prospectively. |
| U2 | Unresolved question | Does “Phase 5 forensic source” mean forensic analysis of model outputs, forensic authentication of candidate evidence, or both? | Phase 7 mentions a report and independent contradiction, but no protocol | Clarify before binding any artifact. |
| U3 | Unresolved question | Does Phase 6 cover baseline profiles only or all transformed conditions? | Handbook provides per-candidate sheets but not condition scope | Decide before reviewer assignment. |
| U4 | Unresolved question | Must adjudicator be a third person? How are non-triggered scores aggregated and score/status conflicts treated? | Handbook only specifies threshold and rationale | Set rules before collecting annotations. |
| U5 | Unresolved question | Is there an authenticated independent contradiction source suitable for PM05-E2? | None found in current repository/history | Investigate source availability; otherwise defer/remove A3 from future research plan. |
| U6 | Unresolved question | Are two repetitions and one target criterion adequate for any intended Phase 7 estimand? | No estimand or power/stability justification found | Decide if design stays diagnostic or requires revised replication. |
| B1 | Blocker | No approved Phase 5 forensic report, protocol, or authentication record is present. | Current checkout/history inventory | Phase 7 stays blocked. |
| B2 | Blocker | No Phase 6 PM01–PM06 independent adjudicated reference set is present. | Handbook exists; annotations incomplete and wrong candidate domain/AI-assisted | Phase 7 stays blocked. |
| B3 | Blocker | No authenticated independent contradiction source for A3 is present. | A3 code/test mechanics only | A3 cannot serve as research condition. |
| B4 | Blocker | Readiness checks status strings, not actual approved artifacts or their hashes. | `phase7_readiness()` | Implement artifact-aware fail-closed checks after requirements are approved. |
| B5 | Blocker | Config validation disallows `execution_authorized=true`, while readiness requires it to return authorized. | `validate_phase7_config()` vs `phase7_readiness()` | Resolve with separate explicit authorization artifact; preserve closed gate. |
| B6 | Blocker | A2 combines ambiguity and dependent-copy volume; A3 evidence absent; estimands/failure criteria unstated. | Proposed Phase 7 config and transform code | Review design before any approval request. |

## Current disposition

**Verified:** Phase 7 remains proposed and blocked. **Not established:** Phase 5 completion, Phase 6 completion, source authentication, or a valid authorization path. These reconstructed specifications are proposals for review, not approvals and not substitutes for missing historical evidence.
