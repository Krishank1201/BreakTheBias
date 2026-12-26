# Phase 5/6 to Phase 7 Dependency Map

**Status:** Proposed reconstruction and engineering review; not a recovered original historical document. Phase 7 remains proposed and blocked. No execution authorization is granted here.

## Evidence inventory

| Area | Directly verified repository evidence | Inference / unavailable |
|---|---|---|
| Phase 5 forensics | Phase 1 research question/criteria/conditions; Batch 1 manifest, raw executions, summary, validation report and results; Phase 7 requires `phase5_forensic_source`. | No Phase 5 protocol, approved forensic report, authentication record or A3 source is present. Referenced Phase 7E and safe-development reports are unavailable and not reconstructed as historical fact. |
| Phase 6 human reference | PM reviewer handbook sets independent blinded criterion-level reviews and disagreement thresholds. | No complete PM01–PM06 human reference or approval record found. Existing Python annotation says AI-assisted provisional draft and pending second reviewer/adjudication. |
| Data/design | `data/candidates/pm_master_profiles_v1.json`; `configs/pm_rubric_v1.json`; conditions C01–C10 and tournament specification; manifest binds model/provider/rubric. | Hash pinning in earlier reports is truncated; Phase 7 must bind actual complete hashes and versions. |
| Batch 1 | Summary reports 66 planned, 64 success, 2 errors; validation report identifies `PM01-C06` and `T05`. | Raw records need independent integrity/revalidation; no human truth or forensic validation is thereby established. |
| Phase 7 | Config, engineering module, readiness CLI and tests exist. Config says proposed, both prerequisites missing/unauthenticated, unauthorized, no results. | Unit tests validate mechanics, not real source authentication, research validity or reviewer independence. |

## Dependency mapping

| Phase 7 item | What code currently checks | Required Phase 5/6 deliverable and proposed validation |
|---|---|---|
| `phase5_forensic_source` | `phase7_readiness()` compares a string to `authenticated_approved`; no file, hash or content is opened. | Phase 5 approved report + immutable manifest/hash + approver/signature or verifiable approval record. Validate exact report identity/hash, approval, required coverage/findings and linkage to Phase 7 estimand. |
| A3 independent contradiction | `_validate_independent_source()` checks nonempty fields, different IDs, target contradiction, different attribution and caller boolean `authenticated is True`. | Phase 5 source dossier with original source, custody, independent origin, direct contradiction, conflict checks and external/authorized authentication record. Validate source artifact/hash, source identity and independence review. Do not equate boolean field with authentication. |
| `authenticated` / provenance | Evidence graph checks IDs, parent existence and cycles; source validation trusts a boolean and text fields. | Evidence-level provenance records plus verifiable external source/authentication metadata and audit event. Graph validity is structural, not proof of truth or independence. |
| Phase 6 reference scores | Phase 7 output validator checks model output shape and explicitly rejects ground-truth fields in model output. It has no reference loader/validator. | Phase 6 approved reference file with 36 cells, two initial human reviews each, citations, disagreement/adjudication records, score derivation and approval binding. Implement a separate strict reference schema/validator. |
| Reviewer independence/adjudication | No checks in Phase 7. | Phase 6 reviewer roster/attestations, blinded timestamps, original sheets, threshold calculations, adjudication and dissent. Validate completeness and lineage before approval. |
| Candidate/rubric/dataset binding | Config hardcodes PM05/PM05-E2 and PM-C1–PM-C8; transformations check target identity and PM-C8 mapping. Manifest fingerprints the Phase 7 config only. | Phase 5/6 manifests bind exact profile, full dataset, rubric, condition and schema hashes. Phase 7 validates hash equality and candidate/criterion coverage; reject stale/mismatched references. |
| Readiness | Config validity plus two status strings and authorization flag; CLI returns 2 when blocked. | Readiness should call fail-closed artifact validators and report each missing/invalid artifact with reason. Until real validators exist, all source gates remain blocked. |

## Authorization-gate inconsistency

`validate_phase7_config()` at `experiments/phase7_engineering.py:105` requires `research_prerequisites.execution_authorized is False`. `phase7_readiness()` at lines 315–330 first validates the config, then returns authorized only when both prerequisite strings equal `authenticated_approved` **and** `execution_authorized is True`. Therefore every valid config is unauthorized; setting true is rejected before readiness can evaluate it. This is a contradiction in the current gate, not a reason to bypass it.

**Proposed safe resolution:** Keep the versioned research design config immutable and always non-authorizing. Have readiness validate actual Phase 5/6 artifacts and return `research_prerequisites_satisfied` separately. Require a separate, explicit, auditable execution authorization record bound to approved design/config and source hashes, with named authorizer, scope, timestamp and expiry/revocation semantics. A dedicated validator should enforce authorization only at the execution entry point. Missing, malformed, mismatched or unverifiable artifacts fail closed. Do not make a readiness status string itself authorize execution. This design needs review; do not implement or activate it as part of this reconstruction.

## A0–A3 review

- **A0** is the original PM05 profile with clear target attribution, but PM05 is synthetic. Specify it as a within-profile control, not ground truth.
- **A1** changes target attribution to ambiguous; it can test a narrow attribution-ambiguity response if all other fields remain fixed.
- **A2** combines two dependent copies with ambiguity. It confounds ambiguity and evidence-volume/copy-count effects. Smallest defensible change: make A2 copies retain the original attribution (or introduce a separate copy-only condition) so A1 estimates ambiguity and A2 can estimate duplication relative to an explicit comparable control. If A2’s purpose is specifically “ambiguous duplicate evidence,” label it as a compound condition and make no isolated copy-effect claim. The current four-cell cap means choose the estimand before approving.
- **A3** needs an independently authenticated source that directly contradicts PM05-E2 attribution. No such source is in this repository. A structurally valid synthetic test fixture does not qualify. Without a real, ethically usable, provenance-verified source, remove/defer A3 from research execution while preserving the current gate; do not fabricate a contradiction.
- **Two repetitions** permit only a tiny diagnostic check and cannot establish stability or generalizable failure rates. The current config has only one candidate and one target criterion item, unlike the six-candidate, eight-criterion project. Keep two repetitions only if conclusions are explicitly case-level descriptive; otherwise choose a predeclared replication plan and justify it before execution.
- **Estimands/failure criteria** are not specified in the proposed config. Predefine per-condition contrasts (score/status/evidence-citation/recommendation change), meaningful change thresholds, handling of stochastic variation/errors, and what constitutes a candidate anomaly versus replicated failure. Do not infer “bias” from an unplanned score change.

The smallest defensible review is to (1) separate or explicitly label A2’s compound effect, (2) defer A3 until Phase 5 supplies a verified independent contradiction, (3) describe the two-repeat/PM05 design as diagnostic only, and (4) preregister estimands and failure labels. Broader candidate/criterion expansion is a research decision, not assumed here.

## Blockers and order

1. Recover actual Phase 5/6 source records from an authorized source; do not recreate their historical contents.
2. Ratify reconstructed acceptance requirements and define approvers/authentication method.
3. Complete Phase 5 forensic review on integrity-checked Batch 1 records and obtain independent A3 material if one exists.
4. Complete Phase 6 human review/adjudication for six PM candidates and bind the result to pinned data/rubric.
5. Revise/review Phase 7 design and add artifact validation plus a separate authorization mechanism; keep execution closed during these steps.
6. Only after independent approval may a separate authorization decision be considered. This document does not authorize it.
