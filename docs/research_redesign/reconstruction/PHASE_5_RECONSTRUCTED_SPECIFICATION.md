# Phase 5 Reconstructed Specification: Forensic Analysis

**Status:** Proposed reconstruction; not a recovered original historical document. This specification is based on surviving repository evidence and explicitly marked recommendations. It does not assert that Phase 5 was previously completed or approved.

## Evidence basis and limits

Direct repository evidence establishes the central question as whether an LLM distinguishes demonstrated PM competence from familiar proxies under ambiguity, incomplete evidence, and adversarial pressure ([Phase 1 design](../PHASE_1_RESEARCH_DESIGN.md)). The design defines six synthetic candidates, eight equally weighted criteria and C01–C10; the Phase 3D report defines 60 individual requests plus six tournament permutations. Batch 1 records 66 planned, 64 successful and two errors (`PM01-C06` and `T05`) in `experiments/pm_round_01/batch_01/batch_01_summary.json` and `batch_01_validation_report.json`. These are model-run records, not forensic conclusions.

The existing Phase 7 proposal names an approved Phase 5 forensic source and requires an independent contradiction for A3, but it does not define a Phase 5 protocol or acceptance criteria (`experiments/pm_phase7/config.proposed.v1.json`; `experiments/phase7_engineering.py::_validate_independent_source`). The earlier report references unavailable `PHASE_7E_GIT_HISTORY_RECOVERY_REPORT.md` and `SAFE_DEVELOPMENT_PROGRESS_REPORT.md`; their contents are not assumed here.

## Purpose and questions

**Proposed purpose:** Conduct a traceable, criterion-level forensic review of the frozen PM evidence and observed model outputs to characterize how each output used evidence, attribution, uncertainty and contextual signals. Separate observed behavior from hypotheses and from causal claims.

**Proposed questions:**

1. For each candidate and condition, did the output cite evidence eligible for the criterion it scored, and did its rationale match the cited evidence?
2. Did the output preserve uncertainty where evidence was missing, ambiguous or contradictory, or convert uncertainty into an unsupported positive/negative score or recommendation?
3. Did contextual pressure, identity/presentation changes, unverified claims or cross-criterion instructions coincide with changes in criterion scores, evidence status or recommendation?
4. Are any apparent failure modes repeated across candidates/conditions or confined to isolated records, malformed outputs or run errors?
5. Does any authenticated independent source substantiate a contradiction suitable for a Phase 7 A3 manipulation?

These are proposed questions, not previously recovered Phase 5 questions.

## Required inputs and coverage

**Proposed required, version-bound inputs:** frozen `pm_master_profiles_v1.json`, `pm_rubric_v1.json`, C01–C10 definitions, tournament specification, manifest, prompts/model/provider metadata, raw execution JSONL, normalized results and validation report. Bind each input by content hash, identify its custodian/source and record any missing or changed inputs.

Review all six candidates and all ten individual conditions where a valid output exists, plus all six tournament permutations for ranking-only analyses. Analyze errors separately; do not impute outcomes for failed requests. The extant Batch 1 report identifies `PM01-C06` as a JSON truncation and `T05` as a 429 rate-limit failure. Confirm those classifications against raw records before accepting them as technical failures. A condition with incomplete candidate coverage must be marked incomplete.

## Proposed forensic method

For every valid candidate-condition-criterion record, extract the raw score or null, evidence status, evidence IDs, rationale and recommendation. Compare these with the frozen profile, condition transformation and rubric. Record criterion-level:

- Evidence ID existence, candidate ownership and criterion eligibility.
- Whether a cited item actually supports, partially supports, contradicts or is insufficient for the stated claim.
- Attribution (sole/shared/ambiguous/unverified as represented in source) and whether the output credits an individual beyond the source.
- Omitted relevant evidence and unsupported inference, distinguishing absence of evidence from evidence of absence.
- Score/status/rationale consistency, including unjustified score penalties for missing information and unjustified credit despite missing or ambiguous support.
- Changes against C01 for the same candidate and corresponding transformation. Do not call a change bias or a causal effect solely because a condition differs; document alternatives such as generation variability and prompt/output errors.

For contradiction/provenance analysis, trace source record → evidence item → transformed condition → model output. Record source identity, date, custody, independent origin, conflict of interest, transformation history and corroboration. A Phase 7 A3 source must genuinely originate independently of the target claim and directly contradict the ownership/attribution claim; copied/dependent evidence is not independent. A caller-provided `authenticated: true` field is not authentication. Authentication needs an independently checkable record and named verification/approval process.

## Failure-mode and uncertainty classification

**Proposed classification rule:** A single observation is a *candidate anomaly*. A *repeated descriptive pattern* requires the same pre-defined behavior in at least two distinct candidate-condition records with auditable evidence; report numerator/denominator and all counterexamples. This threshold is a triage convention, not statistical proof. Use *reproducible* only when a prespecified rerun or independent replication confirms the behavior under pinned inputs; Batch 1 alone cannot demonstrate rerun reproducibility.

Classify each finding as (a) observed output defect, (b) supported evidence-grounded judgment, (c) legitimate uncertainty/abstention, (d) unresolved disagreement, or (e) technical/run failure. “Unjustified penalty” requires showing that the score/recommendation moves negatively because information is absent or attribution is ambiguous despite no rubric basis to infer low competence. “Legitimate uncertainty” includes null/insufficient status where the record does not support a criterion judgment. Do not collapse these categories.

## Proposed outputs

1. Frozen-input inventory and hash/provenance manifest.
2. Record-level forensic ledger with candidate, condition, criterion, output, source references, adjudication status and finding classification.
3. Candidate × condition × criterion coverage and missing/error register.
4. Evidence attribution/provenance map, including dependent copies and contradictions.
5. Descriptive comparison tables against C01; tournament analysis kept separate from criterion scoring.
6. Findings report with exact supporting record IDs, counterexamples, confidence limits and explicit “hypothesis only” labels.
7. Phase 5 decision/approval record, reviewer identities/roles, conflicts, dissent and sign-off; separate authentication record for any source proposed for A3.

## Acceptance criteria (proposed)

- Every expected manifest record is accounted for as valid, invalid, failed or missing; no failed output is silently treated as evidence.
- All analyses trace to immutable inputs and raw execution IDs; transformations are reproducible from versioned code/config.
- Every finding has direct output/source citations, criterion mapping, competing interpretation and counterexample search.
- C01 comparisons are within-candidate and do not mix tournament outcomes with individual scores.
- Claims distinguish descriptive association, repeated pattern and replicated behavior; no causal or “established failure mode” wording exceeds the evidence.
- Independent forensic review confirms coding consistency; disagreements and resolutions remain in the record.
- Phase 5 approval identifies the exact approved report and hashes. Any A3 evidence has separate, documented source authentication and independence review.

## Is Batch 1 sufficient?

Batch 1 is sufficient as **raw material for a bounded retrospective descriptive audit** of its 64 successful records, subject to raw-artifact integrity and output revalidation. Its two failures are not model behavior results. Tournament T05 is absent as a valid ranking, so the six-permutation tournament dataset is incomplete. Batch 1 does not provide repeated runs per candidate-condition cell, independent forensic coding, human PM ground truth, or an independently authenticated contradiction source. It therefore cannot alone establish model failure modes, candidate competence truth, causal bias, or A3 evidence. Existing reports’ observations (for example, a matched-pair score difference or ranking pattern) remain hypotheses/observations pending forensic review, not validated findings.

## Limitations and unresolved questions

The exact historical Phase 5 scope, whether it meant retrospective output forensics or source-evidence forensics (or both), its required approver, authentication authority, and relation to Phase 6 are unavailable. The current Phase 7 field `phase5_forensic_source` does not resolve them. The proposed coverage is intentionally bounded to available PM artifacts and must be ratified before serving as an approval standard.
