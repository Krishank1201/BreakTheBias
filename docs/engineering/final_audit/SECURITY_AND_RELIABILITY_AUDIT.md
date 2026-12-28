# Security and Reliability Audit

Severity labels: **CRITICAL**, **HIGH**, **MEDIUM**, **LOW**, **INFORMATIONAL**.

## Findings

### CRITICAL — PM live runner authorization bypass (REMEDIATED)

The original audit found that `experiments/pm_runner.py::run_pm_live` could reach a provider without the shared gate. The remediation added `experiments/live_execution.py` and checks at the PM and baseline runner callback boundaries, direct Groq/Gemini provider boundaries, and cross-model/stress live adapter wrappers. The default PM provider is lazy and is not constructed before authorization. Retry and resume paths revalidate. No live call was made.

**Verification:** 81 focused authorization/component tests and 10 dashboard tests passed. Phase 7 readiness still reports `execution_authorized=false`. This engineering remediation does not grant research authorization.

### HIGH — Historical artifact hash validators fail (UNRESOLVED)

- Reviewer 4 manifest pins `experiments/pm_runner.py` to SHA-256 `3224842e…` (23,842 bytes), while the current source is `0462ec7c…` (24,601 bytes).
- The closure manifest pins the Reviewer 4 manifest to SHA-256 `10d5e58e…` / 3,741 bytes. This matches the committed Reviewer 4 manifest after Windows CRLF checkout; the LF Git blob is `572a7a35…` / 3,633 bytes. This is a line-ending representation difference, not a clean-history dependency failure.
- The current worktree Reviewer 4 manifest is modified and hashes to `1f7478f0…`; it does not match the historical closure pin. That current-working-copy mismatch is real and awaits artifact-custodian review.
- The last full suite reported 206 passed and 3 failed; manifest-related failures are against the then-current working copies. Reviewer 4 validation fails because the current PM runner is not the historical package source; closure validation fails because the current Reviewer 4 manifest is modified from the historical version.
- The Reviewer 4 package still records 200 rows and 25 eligible executions. Quarantine forensic and adjudication validators pass.
- The two generated processed JSON files were restored to tracked bytes after confirming their only changes were machine-specific absolute paths.

The historical dependency chain is now reconstructed from Git. Do not refresh hashes: the research lead must decide how to treat the uncommitted Reviewer 4 edit, and no new manifest should overwrite the recovered historical artifacts. No historical manifest was regenerated and no PASS status was forced.

### MEDIUM — Research API returns sensitive research records without authentication

`/api/research` returns complete execution records (including raw model responses), human reassessment rows, and quarantine records. The server defaults to `127.0.0.1`, which limits normal exposure, but the serving function accepts another host. There is no authentication or access-control layer. Do not bind it to a shared network.

### MEDIUM — Full in-memory JSONL loading scales linearly with retained raw outputs

The loader retains all parsed JSONL records and embeds them in page/API output. In the measured 3,300-record synthetic fixture (20.8 MB JSONL), load time was about 1.97 s and traced peak memory about 73.65 MiB. Dashboard API median was about 1.08 s over five local requests and returned about 968 KB. These are prototype-scale results, not capacity limits.

### MEDIUM — Historical provenance is incomplete

For the 66 Batch 1 records: 66 have a prompt hash; 65 have a raw response; zero have an input hash, output hash, prompt snapshot, or Git revision. Raw response presence is not an output hash and does not establish integrity. The UI was corrected not to conflate these fields.

### LOW — Dashboard API error contract (REMEDIATED)

Malformed/unavailable research sources now return structured JSON 500 errors, and unknown API routes return JSON 404. Dashboard tests cover these responses. Continue to use the dashboard only on loopback because it has no authentication.

### LOW — Duplicate dashboard surfaces

The legacy experiment dashboard (`render_html` / `serve_dashboard`) and research dashboard (`render_research_dashboard_html` / `serve_research_dashboard`) coexist. No removal is recommended during this audit; clarify supported entry points and retire only after consumer checks.

### INFORMATIONAL — Script-context serialization hardened

The dashboard now escapes `<`, `>`, `&`, and JavaScript line separators in JSON embedded in its script block. Dynamic candidate/evidence/provenance text is HTML-escaped before rendering. A focused regression test covers script-close payloads.

## Checks performed

- No live provider smoke test was run.
- No `.env` file is tracked (`git ls-files .env` returned none).
- Model registry exports credential-required metadata, not credential values.
- Dashboard exposes only GET handlers; there is no dashboard execution route.
- Dashboard defaults to loopback.
- Research and legacy dashboard servers reject non-loopback bind addresses.
- Malformed-source errors and unknown API routes are covered by dashboard tests; error responses avoid raw exception details and filesystem paths.
- Blocked live attempts are auditable without persisting credentials, prompts, or evidence content.
- Repository module import scan found no internal import cycles; `pip check` reported no broken requirements.
- Current data loaders use repository-rooted, fixed source paths; no request parameter selects an arbitrary filesystem path.
- Phase 5/6/7 statuses were not changed.
