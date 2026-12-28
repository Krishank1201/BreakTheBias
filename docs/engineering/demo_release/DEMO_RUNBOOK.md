# Break the Bias Offline Demo Runbook

## What this demo is

This is a local, read-only walkthrough of the existing prototype. It displays synthetic PM profiles/evidence, previously recorded research outputs, preparation registries, and governance state. It does not evaluate candidates anew, run stress tests, execute comparisons, or call a provider.

Current required state: Phase 5 `OPEN`; Phase 6 `PREPARATION_ONLY`; Phase 7 unauthorized; `execution_authorized=false`.

## Prerequisites

- Windows PowerShell, repository worktree, and Python 3.11 or newer (the `pyproject.toml` minimum).
- Install project dependencies in an isolated virtual environment:

  ```powershell
  py -3.11 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
  ```

- Provider credentials are not required. Do not copy real credentials into the workspace or start a provider smoke test.
- Run from the repository root (`BreakTheBias` containing `pyproject.toml`).
- Preserve the current dirty worktree. Do not clean, reset, stash, or restore the Reviewer 4 manifest.

**Environment caveat:** the fresh-start browser verification for this handover used the installed Python 3.10.11 because the available Python 3.13.2 environment does not have the `groq` dependency installed. Python 3.10.11 is below the project's declared minimum. Dependency installation under Python 3.13 previously failed with a PyPI TLS error. The browser smoke test therefore proves this workstation's current local startup, not a clean supported-runtime installation.

## Start and verify

Choose an unused local port; the verified run used 8502. From the repository root:

```powershell
python dashboard/app.py --mode research --repo-root . --port 8502
```

The server binds to loopback only. In another PowerShell window:

```powershell
Invoke-WebRequest http://127.0.0.1:8502/ -UseBasicParsing
```

Expect HTTP 200 and HTML for **Break the Bias — Unified Research Platform**. Open `http://127.0.0.1:8502/` in a browser. The app does not need `.env`, provider credentials, or external network access.

Do not run `scripts/smoke_test_providers.py`, a live runner, or an execution workflow. The controls are intentionally blocked; do not try to bypass them.

## Six-minute demonstration sequence

1. **Overview (30 sec):** explain the evaluation-integrity question and point out the Phase 5/6/7 warnings. Say explicitly that displayed recorded outputs are historical and the six PM candidate profiles are synthetic.
2. **Candidate Evaluation (60 sec):** select PM01. Expand its recorded C01 evaluation. Show the displayed aggregate score, recommendation, eight criterion rows, evidence statuses, and evidence references. Label the displayed `82.5` / `ADVANCE` example as an existing recorded output, not a newly generated result or an employment recommendation.
3. **Evidence Explorer (45 sec):** search for `PM01-E1`; show its mapped criteria, source type, attribution, and synthetic evidence status. Clear the query and demonstrate the explicit no-match empty state with a deliberately unmatched search, then clear it.
4. **Research Analytics (45 sec):** distinguish existing totals (66 planned, 64 successful, 2 errors) from today's demo actions. Explain that no new evaluation ran.
5. **Quarantine Forensics (40 sec):** point out the separate 34 quarantined executions / 101 issues and state that quarantined data is not included in the eligible 200-record set.
6. **Stress Testing (35 sec):** show all 13 definitions and the `NOT_EXECUTED` status. Explain that definitions are not test results.
7. **Cross-Model and Orchestration (45 sec):** describe the comparison registry as `PROPOSED_NOT_EXECUTED` with no executed comparisons. Show the five orchestration workflow types blocked and provider calls disabled.
8. **Provenance (50 sec):** show available hashes and explicit `HASH_PRESENT_NOT_VERIFIED` / unavailable states. Mention historical runtime-binding gaps and the unresolved Reviewer 4/closure hash chain.
9. **Close (30 sec):** state that this is an engineering prototype demo only; Phase 7 is unauthorized, Phase 5 remains open, and no research-readiness claim follows.

Avoid describing the dashboard's historical score display as a result from the live candidate profiles; do not equate synthetic evidence, mock tests, or preparation artifacts with independent human validation.

## Shutdown

Return to the server's PowerShell window and press `Ctrl+C`. Confirm the chosen port is no longer listening:

```powershell
Get-NetTCPConnection -LocalPort 8502 -State Listen -ErrorAction SilentlyContinue
```

Close the browser tab when finished. Do not terminate an unrelated process if the port is occupied; select another loopback port and restart.

## Troubleshooting

- **Port already in use:** choose another port (for example 8503) and use the same value in the URL.
- **Missing dependency/import error:** confirm the selected Python is 3.11+ and install `.[dev]` into the intended virtual environment. Do not fall back silently to the global interpreter; this workstation's 3.10.11 is unsupported.
- **Dashboard data unavailable/empty:** run from the repository root and inspect the dashboard's source-availability state. Do not interpret missing files or zero rows as research outcomes.
- **Malformed source/error response:** stop the walkthrough and preserve the error code. Do not edit historical JSON/JSONL or regenerate manifests to make the view load.
- **Live operation blocked:** expected. Do not modify Phase 7 authorization or launch a provider smoke test.
- **Network/access issue:** the dashboard is unauthenticated and must stay on loopback; never bind it to a shared network.
