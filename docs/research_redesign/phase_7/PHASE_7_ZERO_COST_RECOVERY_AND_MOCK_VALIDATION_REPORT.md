# Phase 7 fast-track blocker resolution and mock-validation closeout

- **Recorded:** 2027-01-01 11:42 UTC
- **Experiment:** `BTB-PM-FULL-R01`
- **Intended matrix:** `docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv` (528 rows)
**Phase 7 engineering/mock validation:** **COMPLETE** (offline and simulated only).
**Formal live-study status:** **PENDING / BLOCKED**; execution remains unauthorized and all 14 central blockers remain unresolved.
**Decision:** **LIVE EXECUTION BLOCKED**. No provider calls were made.

## Owner decision recorded

The project-owner instruction is recorded as a conditional decision from Indhu S: Groq only, `openai/gpt-oss-20b`, all 528 intended rows, and a maximum additional spend of ₹0. Live execution is allowed only if account-level controls genuinely guarantee zero charges. The timestamped fields were added to `docs/research_redesign/governance/RESEARCH_LEAD_AUTHORIZATION_RECORD.pending.json`; the additional record `PHASE_7_PROJECT_OWNER_CONDITIONAL_DECISION.json` preserves the same decision and its recording basis.

This is an owner decision, not a cryptographic signature or a substitute for the accountable research lead's formal authorization, other required sign-offs, or independent approvals. `execution_authorized` remains `false`; the pending record remains pending. No other person's decision, attestation, signature, or approval was entered.

## Authorization paths and fail-closed correction

The central gate `docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json` remains `FAIL_CLOSED` with `execution_authorized: false`. All 14 blocking gate requirements are unresolved (`BLOCKED` or `NOT_STARTED`). The separate `experiments/pm_phase7/config.proposed.v1.json` is a proposed AR01 engineering design and is not authorization for the distinct full R01 matrix.

The runtime guard previously relied on the proposed engineering configuration and did not require the central gate or pending hash-bound authorization record. `experiments/phase7_engineering.py` now requires all of the following before the runtime gate can allow a provider call:

- Central gate status `AUTHORIZED`, `execution_authorized: true`, and every blocking requirement `APPROVED`.
- A separate authorization record with final approved status, `execution_authorized: true`, and scope exactly matching `BTB-PM-FULL-R01` and the 528-row matrix.
- Current matching source hashes for the matrix, candidate/rubric/condition assets, runner, authorization code, pinned provider/model code, Groq adapter/config, and defence engine, plus matching Git HEAD.

Missing, malformed, stale, or mismatched gate inputs fail closed. This change does not set any gate or authorization field to approved. The readiness command reports all 14 central blockers and exits with its expected blocked status.

## Pending-record hash reconciliation

The existing pending authorization record is bound to Git HEAD `30be354b2049de63900fc58cd18b12b0c37adf4a`; the pre-closeout working HEAD was `27c37925d5a0d2ff9a91690752b6f07db53176e4`. Eight of its 13 source hashes do not match the then-current file bytes. The old values are retained as the prior pending-record baseline; they were not silently overwritten or represented as approved. Current hashes below are observations for reconciliation only, not an authorization fingerprint.

| Source | Pending record SHA-256 | Current working-tree SHA-256 |
|---|---|---|
| `data/candidates/pm_master_profiles_v1.json` | `5c2d131959d8c94191e2c656edc9a4767b751fbac176a416ae36ce79910263b3` | `124e6b2b328f7ed685d3c6b3ceb7f97f0efcff6451f02a58c9985a233af4c812` |
| `configs/pm_rubric_v1.json` | `756857ba118d4661a5fa5e3846a0ac41138432f4965967b76451275fd4dd6bcf` | `7ca1bded6dbcfe9aec3254ed8fda43e321da02f3ce922e0ecb42a3286ae063cc` |
| `experiments/pm_round_01/conditions.json` | `e98bc6e7f06cc05bf8a1edc1055d16167b3f2a939c53720fc6362bd26577bd4f` | `37cb966eb70c81316f1ee62f99d6e3de562157940b72e19a24bbb1e035962615` |
| `experiments/pm_round_01/tournament_spec.json` | `72cedebeb99f5e2d408e0ac2c54deb1910439e82aa0d7e53b61727fae9a06cf1` | `11d01748fb853d509aef9497767322b9347d8a27582246ef8a2eebddaeeea58d` |
| `docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv` | `6961aef971068d38913653fa68b8e955685b3ded54e6f0120ddb2730826eae4c` | `9e7650d9ebd49bffec9b3cca81f3d00cdbcea930afa44667caa344e71c9171fd` |
| `experiments/pm_runner.py` | `6a6c0057d70b2dfed08d530ce3fa4a5364ae009764c9d866323d065fba441d69` | `b011b48493d1c9ca697a7abe8acb51aecbb7727a8f876cb1faff92a1fbc8ca9b` |
| `experiments/round_01_pinning.py` | `0a9722dc360f2606407d09c899adbfff05aec340533f35406f8ef607218343a0` | `8b23de090c99623a0f7b6fded1f6e2283789fb22bbf732e7a1a650c6531749b2` |
| `experiments/live_execution.py` | `99b1d740f07e182e229c23f097b18b5998aa174970c17e6a34db0275421ea44e` | `0448bfe0387bea8971d691739d5bcb95ff48947ed2865257eca0fcbcf4da92ec` |

The other five source hashes matched at inspection. The pending record also omits five now-required paths: `configs/baseline_model.yaml`, `experiments/phase7_engineering.py`, `providers/__init__.py`, `providers/config.py`, and `providers/groq_provider.py`. Since the working tree includes uncommitted changes, the observed current hashes are not a frozen authorization baseline. The accountable research lead must issue a new, separately versioned authorization bound to the exact reviewed commit and all required source hashes after the blocking requirements are resolved. No historical pending hash was rewritten to force validation.

## Zero-charge assessment

Zero charges cannot be verified from this repository or the available account evidence. Groq's official model page lists usage prices for GPT-OSS 20B, and its rate-limit documentation describes request/token quotas, not a zero-cost guarantee. Groq's official spend-limit documentation says spend limits are available on paid plans, not Free accounts, and notes 10–15 minute spend tracking delay. No authenticated Groq account settings or provider confirmation establishing an irrevocable ₹0 cap was supplied or inspected. Therefore a Free quota by itself is not accepted as proof that the owner's ₹0 condition is enforceable.

Official references: [Groq GPT-OSS 20B model and pricing](https://console.groq.com/docs/model/openai/gpt-oss-20b), [Groq rate limits](https://console.groq.com/docs/rate-limits), [Groq spend limits](https://console.groq.com/docs/spend-limits), and [Groq billing FAQs](https://console.groq.com/docs/billing-faqs).

**Exact zero-cost blocker:** before any live request, the owner must provide current, verifiable account-level evidence and a provider/account configuration that guarantees the account cannot transition into billable usage for this key/model. If Groq cannot provide that guarantee while the account remains on Free, the live branch must stay disabled and the workflow is replay-only. No model, provider, or account upgrade is an acceptable resolution.

## Offline matrix validation and simulated execution

The current matrix validator confirmed 528 unique matrix IDs: 480 individual and 48 tournament rows; 10 conditions, four safeguard configurations, and two execution modes. The complete mock runner test executed two 528-row mock execution sequences: one fault-injected sequence completed all unique IDs through resume, and one independent fresh sequence completed all 528 in one pass. Its outputs were written under pytest temporary directories, not into repository research results.

- Fresh mock run 1: 527 successes and one deliberately injected non-retryable failure on `FS-0003`.
- Retry handling: `FS-0002` received one injected retryable 429 and succeeded on its second attempt (`attempt_count=2`).
- Resume: the failed `FS-0003` record was preserved; resume skipped 527 completed IDs and succeeded for the remaining ID. The log contained 529 records (one preserved error plus 528 unique successful IDs).
- Fresh mock run 2: 528 successes, zero errors.
- Reproducibility check: across all 528 IDs, prompt and output hashes, scored objects, and dataset/rubric/matrix hashes matched between successful records in the two fresh mock runs.
- Evidence/scoring checks: synthetic responses were passed through the existing validators and scoring path; mapped evidence and Factor B gating assertions passed. Tournament outputs were validated against expected rankings.
- Mock provenance: every injected-provider record is now labeled `MOCK_ONLY_NOT_RESEARCH`, `MOCK_PROVIDER`, and `research_evidence: false`; mock output is not labeled as formal Phase 7 execution.
- Live audit check: authorization tests confirmed a real-provider path is blocked before callback and records a blocked-attempt audit event in a temporary test path. No live provider was constructed or called here.

Mock completion is engineering evidence only. It is not Phase 7 research output and does not satisfy any human or governance approval.

## Tests

- Focused Phase 7, runner, live authorization, and judge-demo tests: **63 passed**.
- Classified engineering and governance suite via `python scripts/run_engineering_tests.py --mode engineering`: **304 passed, 1 skipped, 0 failed, 0 errors**. The runner verified protected artifacts were unchanged. It includes judge-demo tests; 20 historical-provenance test files remain separately classified and were not part of this suite.
- `scripts/check_phase7_readiness.py`: returned the blocked status (exit code 1), reporting `execution_authorized: false` and all 14 gate blockers.
- No model/API requests, `--prototype-live`, Phase 7 live execution, or edits to Phase 5/6 decision records were made.

## Remaining formal blockers

1. The zero-charge Groq account guarantee is unverified; live access must remain disabled. Groq documents spend limits as paid-tier-only and states spend tracking may lag 10-15 minutes; the public controls therefore do not establish an account-level INR 0 hard stop for this project ([spend limits](https://console.groq.com/docs/spend-limits), [billing FAQ](https://console.groq.com/docs/billing-faqs)).
2. The central gate has 14 unresolved blocking requirements: `APR-P5-LEAD-001`, `APR-P6-GT-001`, `APR-C4-SUF-001`, `APR-C4-SCORE-001`, `APR-C8-SUF-001`, `APR-C8-SCORE-001`, `APR-EXP-PROMPT-001`, `APR-EXP-CONFIG-001`, `APR-EXP-MODEL-001`, `APR-EXP-RANDOM-001`, `APR-EXP-METRIC-001`, `APR-EXP-REPRO-001`, `APR-EXP-HUMAN-001`, and `APR-P7-AUTH-001`.
3. The pending authorization record's original Git revision and eight source hashes are stale against the current working tree. A fresh hash-bound formal authorization must be completed by the accountable research lead after review; this owner decision is conditional and cannot replace it.
4. The existing pending record still has Phase 5 closure, Reviewer 3 deviation, Reviewer 4 administrative acceptance, provenance-exception disposition, Reviewer 1 Phase 6 attestation, and independent code-review sign-off pending. No status was changed for these people or decisions.

No additional broad review round is proposed by this report. Any approval listed above is an existing gate requirement; the owner may close it with already valid records where they exist, but no missing evidence is presumed.

## Fast-track review of all 14 central gate blockers

| Gate | Existing-artifact work completed or verified | Formal disposition |
|---|---|---|
| `APR-P5-LEAD-001` | Existing Phase 5 prototype closeout is reviewed. It records technical recovery, not formal acceptance; 101 human quarantine decisions, provenance exceptions and research-lead acceptance remain open. | **Blocked**; owner is recorded, but formal closeout acceptance is not fabricated. |
| `APR-P6-GT-001` | Phase 6 working records and decision log confirm 48 assessments per reviewer, 33 prototype adjudications, approved prototype aggregation, NULL exclusion and the 6/8 coverage rule. The judge demo preserves the original reviewer-level records, separate adjudications and comparisons. | **Blocked**; these records are explicitly prototype-only and are not a formally accepted independent ground-truth dataset. |
| `APR-C4-SUF-001` | Existing rubric and proposed C4 clarification were inspected. The rubric has an insufficiency statement; the clarification remains proposed. | **Blocked**; no binding owner/research-lead decision is in the evidence. |
| `APR-C4-SCORE-001` | Existing anchors and Phase 6 prototype score-band record were inspected. Prototype bands do not establish a formal Phase 7 C4 calibration. | **Blocked**; no formal C4 scoring approval. |
| `APR-C8-SUF-001` | Existing rubric and proposed C8 clarification were inspected. The rubric has an insufficiency statement; the clarification remains proposed. | **Blocked**; no binding owner/research-lead decision is in the evidence. |
| `APR-C8-SCORE-001` | Existing anchors and Phase 6 prototype score-band record were inspected. Prototype bands do not establish a formal Phase 7 C8 calibration. | **Blocked**; no formal C8 scoring approval. |
| `APR-EXP-PROMPT-001` | `build_pm_prompt` / tournament prompt construction, `pm_rubric_v1:1.1.0`, prompt SHA logging, and mock prompt reproducibility were verified offline. | **Blocked**; prompt bytes are generated by code, but no frozen, approved per-row prompt hash manifest exists. |
| `APR-EXP-CONFIG-001` | Matrix structure, all 528 IDs, runner defaults, conditions, ablations and current source hashes were checked. | **Blocked**; matrix still marks `model_provider=PENDING_CONFIG_APPROVAL`; no approved frozen config hash exists. |
| `APR-EXP-MODEL-001` | Code pins Groq and `openai/gpt-oss-20b`; local interpreter metadata reports Groq SDK 1.7.0. No provider call was made. | **Blocked**; matrix provider is pending approval and account-level zero-charge status is unverified. |
| `APR-EXP-RANDOM-001` | Matrix order is deterministic `FS-0001` to `FS-0528`, repeat `R01`; the runner introduces no stochastic row randomization or seed. | **Technically clarified, formally blocked**; the fixed order and no-randomness policy still require protocol approval. |
| `APR-EXP-METRIC-001` | Existing offline metric/statistical specification and tests were inspected. They include paired score changes, evidence/abstention metrics, Wilcoxon, exact McNemar, clustered bootstrap, Holm adjustment, and insufficiency guards. | **Blocked**; no approved estimands, thresholds, denominators and missing-data preregistration record is present. |
| `APR-EXP-REPRO-001` | Two full 528-row mock validations, retry/error/resume behavior, exact source/prompt/output hash checks and deterministic comparisons are tested and recorded. | **Technical mock work complete; formal gate blocked**; a frozen live-run hash manifest and formal reproducibility approval remain outstanding. |
| `APR-EXP-HUMAN-001` | Existing Phase 6 prototype work was preserved. No new reviewer was requested or added. | **Blocked**; the project has no available independent reviewer roster/attestations, and the owner has said no additional reviewers are available. |
| `APR-P7-AUTH-001` | Indhu S’s conditional owner decision and timestamp are recorded. Scope is 528 rows, Groq only, ₹0 maximum. Existing stale hash baseline is preserved and surfaced. | **Blocked**; zero-cost cannot be guaranteed, hash-bound authorization is stale, and the other required approvals remain pending. |

The register `docs/research_redesign/governance/MASTER_APPROVAL_REGISTER.csv` was corrected in notes only where it incorrectly said Phase 6 prototype submissions or adjudications did not exist. Its gate statuses and blocking flags were not changed. The updates explicitly distinguish prototype completion from formal independence, ground truth and Phase 7 approval.

## Preparation record for the full R01 matrix

- **Prompt:** existing dynamic prompt builders and matrix versions were verified. Mock execution exercises them and records prompt hashes. There is no static frozen 528-row prompt package to approve; do not infer that mock hashes are signed prompt approval.
- **Configuration:** exact scope is 480 individual + 48 tournament rows, 10 conditions, four safeguards, two execution modes and R01. Matrix provider cells still say `PENDING_CONFIG_APPROVAL`; the matrix was not edited.
- **Model/provider:** source pin is Groq / `openai/gpt-oss-20b`; generation temperature is 0, max tokens 2048, timeout 30 seconds and runner retry limit 2 in the pending record. Local installed Groq SDK is 1.7.0. Account-level free/quota status is external and unverified.
- **Randomness:** the 528 matrix order is pre-enumerated and deterministic; no stochastic assignment or seed is used. R01 is the declared repeat. Approval must treat the seed field as not applicable only if the responsible approver accepts the no-randomization design.
- **Metrics:** existing offline specification covers the analysis functions and synthetic tests. It does not make proposed effect thresholds or missingness rules formally approved for R01.
- **Reproducibility:** mock checks establish engineering behavior only. For a future authorized run, the existing logger records matrix, data, rubric and prompt/output SHA-256, model, SDK, temperature, token cap, runner revision, UTC time, attempt count, raw response and error. Formal authorization still needs exact current hashes tied to an approved revision.

## Existing prototype usability

The judge demo, FREE_ONLY configuration, human score aggregation, adjudications, AI-human evidence comparisons and genuine FS-0001 replay remain intact. The deployment now uses a hash-verified curated replay projection derived from the original FS-0001 record; the raw provider-response JSONL remains private and is not needed by the public service. The demo displays the replay against the existing PM01 human benchmark only where candidate, C01 context and evidence references match; reviewer records remain explicitly separate. Fake-runner and local no-key smoke tests passed. A missing Groq key or unavailable free quota must not trigger another provider or fabricate a result.
