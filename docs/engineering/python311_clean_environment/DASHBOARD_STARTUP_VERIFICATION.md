# Dashboard Startup Verification

## Fresh process

Using the clean venv interpreter:

```powershell
python dashboard/app.py --mode research --repo-root . --port 8503
```

The app started on `127.0.0.1:8503`. A local request returned HTTP 200, `text/html; charset=utf-8`, and 839,072 UTF-8 bytes. The browser displayed **Break the Bias — Unified Research Platform**.

No provider credentials were required. No provider client was constructed and no model request or live experiment was made.

## Browser checks

After a fresh navigation/reload in the browser:

- All 8 navigation links had matching target sections.
- 6 candidate cards were displayed; candidate selector contained 6 candidates plus “All candidates”.
- Evidence Explorer contained 24 rows.
- PM01/C01 displayed a previously recorded evaluation with recommendation `ADVANCE`, an aggregate score, and 8 criterion rows. This output was not generated during this verification.
- An unmatched evidence search showed the explicit no-match empty state.
- Candidate PM01 plus condition C01 returned one filtered execution.
- Stress section displayed 13 definitions, all `NOT_EXECUTED`.
- Cross-model registry displayed `PROPOSED_NOT_EXECUTED`; no comparison records or results existed.
- Orchestration displayed 5 blocked workflows.
- At viewport `innerWidth=375`, document `scrollWidth=360`; horizontal overflow was false.
- 0 browser page errors, 0 console errors, 0 HTTP responses with status >=400, and 0 external requests were observed after reload.

Dashboard API and failure behavior (malformed/missing source, invalid filters, unknown routes, unsupported methods, safe error responses, read-only behavior) is covered by the clean-environment dashboard tests. Those error fixtures were not induced in the live demo page.

## Shutdown

The exact Python 3.13 process was identified by its executable and command line, stopped by PID, and the 8503 listening socket was confirmed closed. No process remained.

## Interpretation

The dashboard is read-only and loopback-only, but has no authentication. Do not expose it to a shared network. Existing counts and evaluation displays are repository records; they are not evidence of new execution or independent human validation.
