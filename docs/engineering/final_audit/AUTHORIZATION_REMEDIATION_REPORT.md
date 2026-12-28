# Live Execution Authorization Remediation

## Status

The Phase 7 gate is now enforced before live provider invocation in the PM runners and both production provider adapters. Under the current Phase 7 configuration, authorization remains false and all protected routes fail closed. No live provider call or research execution was performed.

This is an engineering guard only; it does not approve a study or alter any authorization register.

## Original defect

`run_pm_live` had a direct callable-injection path and a default Groq path without a mandatory check at the runner boundary. The default provider was constructed before any research gate check. Direct calls to `GroqProvider.generate` and `GeminiProvider.generate`, including smoke-test and package-level `providers.generate` entry points, also had no shared Phase 7 enforcement.

## Live execution call graph

```text
PM CLI / direct run_pm_live
  -> authorize_live_execution(execution_id, workflow_id, provider, model)
  -> injected callback OR lazy default Groq adapter
       -> GroqProvider.generate
            -> authorize_live_execution before SDK client construction
            -> authorize_live_execution before each network/retry attempt
            -> Groq SDK request

Baseline runner CLI / direct run_round_01
  -> authorize_live_execution(execution_id, provider, model) before each callback/retry
  -> CLI _live_call
       -> GroqProvider.generate
            -> same adapter-level gate

providers.generate
  -> get_provider / construct adapter (no network operation)
  -> adapter.generate
       -> authorize_live_execution before SDK client construction and each request

scripts/smoke_test_providers.py
  -> adapter.generate
       -> same adapter-level gate

Future cross-model or stress live adapter
  -> execute_live_cross_model / execute_live_stress_test
  -> authorize_live_execution
  -> adapter.execute

UnifiedOrchestrator
  -> planning/readiness only; no provider execution method exists
```

Repository search found provider SDK client construction and invocation only in `providers/groq_provider.py` and `providers/gemini_provider.py`. `OfflineCrossModelAdapter` and `OfflineExecutionAdapter` remain no-call implementations.

## Enforcement details

- New shared guard: `experiments/live_execution.py`.
- The guard calls the existing `require_phase7_execution_authorized`; no parallel authorization state or bypass flag was added.
- Both `run_pm_live` and `run_round_01` check before every injected provider callback. This protects callback injection, retry and resume.
- Provider adapter `generate` methods check before SDK client creation and repeat the check immediately before each SDK request/retry.
- The PM default adapter is lazily constructed only after the runner gate passes.
- Malformed, missing or inaccessible authorization data fails closed. Unexpected authorization-check exceptions are reduced to a safe error class in the audit record.
- Every blocked attempt appends a credential-free JSONL record to `results/audit/live_execution_attempts.jsonl`: attempt ID, execution/workflow IDs when available, provider/model, blocked outcome, reason, UTC timestamp and Git revision.
- Audit persistence failure also blocks execution and returns a clear error. Credentials, prompts, candidate evidence and provider responses are not included in blocked-attempt records.
- Dashboard service functions reject non-loopback bind addresses. API unknown routes return JSON 404; data loading/validation errors return structured JSON 500 without exception details or filesystem paths.

## Regression evidence

Offline tests verify:

- Direct PM runner attempt blocks before callback execution.
- The PM default provider/configuration is not constructed before the runner authorization check.
- Direct Groq/Gemini calls block before SDK client construction under current project authorization.
- Missing, malformed and invalid/expired-gate errors block and are audited.
- Gate is rechecked before retries/resume attempts.
- Cross-model and stress live execution wrappers block before adapter invocation.
- Orchestration remains blocked.
- Mock SDK response tests use only fake clients and an isolated mocked authorization check; no provider request is made.
- Offline stress and cross-model adapters remain usable without research authorization.
- Audit records do not contain test credentials.
- Dashboard malformed-source errors, unknown API routes and loopback bind restrictions are tested.

The focused authorization/component suite passed **81 tests**; the dashboard suite passed **10 tests** independently. The last full-suite run covered **209 tests** and completed with **206 passed, 3 failed**; all three failures concern the pre-existing Reviewer 4/Phase 5 closure source-hash dependency mismatch. One additional default-provider regression test was added afterward and passed in the focused run; the current suite collects 210 tests. Test and validator writes to historical manifests were suppressed. Historical manifests were not regenerated.

## Authorization state

- Phase 5: `OPEN`.
- Phase 6: `PREPARATION_ONLY`.
- Phase 7: unauthorized; existing readiness reports missing Phase 5 forensic source and Phase 6 human ground truth.
- `execution_authorized=false`; no approval entry or research manifest was changed.
- No live provider calls, experiments, human judgments or historical outputs were created.

## Remaining limits

- The existing Phase 7 readiness configuration has no independent time-expiry field. This remediation relies exclusively on the existing gate and fails closed when it rejects or cannot validate. Expiry semantics require a separately approved change to the shared gate.
- New future live adapters must use the protected cross-model/stress wrapper or invoke the shared guard at their lowest provider boundary.
- The current modified Reviewer 4 manifest pins `experiments/pm_runner.py` to SHA-256 `3224842e…` (23,842 CRLF bytes), while the current protected source is `0462ec7c…` (24,601 bytes). The committed Reviewer 4 manifest instead pins the recoverable historical runner at `175c0fc7…` (`37695065…`, 22,583 CRLF bytes). The closure's `10d5e58e…` / 3,741-byte pin matches the committed Reviewer 4 manifest's CRLF checkout bytes; the corresponding LF Git blob is `572a7a35…` / 3,633 bytes. The closure mismatch observed by the validator is due to the uncommitted Reviewer 4 manifest edit, not an unexplained clean-history dependency.
- The initial 194-pass/1-failure report was superseded by the 209-test full-suite run (206 passed, 3 failed); the current 210-test collection includes one additional focused-passing authorization regression. None of the three failures indicates a changed authorization state.

## Historical artifact and dataset reconciliation

- The Reviewer 4 manifest diff changes its `pm_runner.py` source pin from SHA-256 `37695065…` (22,583 CRLF bytes) to `3224842e…` (23,842 CRLF bytes). Both source versions are recoverable from Git: the original pin matches commit `175c0fc7…`; the changed pin matches commit `5e6c4622…`. Git does not preserve the author, time, or intent of the uncommitted manifest edit.
- The Reviewer 4 package files and recorded counts remain 200 criterion-level rows across 25 eligible executions; its validator reports the current source-artifact mismatch. The manifest's stored `validation_status: PASS` is historical metadata, not a current validation result.
- The clean committed Reviewer 4 manifest's Git blob hashes to `572a7a35…` (3,633 LF bytes). Its Windows CRLF checkout bytes hash to `10d5e58e…` (3,741 bytes), exactly matching the closure's dependency entry. The line-ending difference explains the apparent clean-manifest hash discrepancy.
- Batch 1 commit `a2b6e687…` contains a recoverable runner blob in its tree, but execution rows lack per-run source revisions/hashes; exact runtime source per execution remains unverified.
- The two generated processed JSON files differed only in absolute machine-specific paths. Their original tracked path values were restored and verified byte-for-byte against `HEAD`; no candidate content or QA results were changed.
- Reconciliation validators against the current worktree: Reviewer 4 package **FAIL** (current runner differs from the historical pin); Phase 5 closure **FAIL** (current uncommitted Reviewer 4 manifest differs from its historical pin); quarantine forensic and adjudication validators **PASS**. No manifest builder was run and no historical validation status was forced to pass.
