# BreakTheBias judge demo — FREE_ONLY deployment

This guide supersedes the older `JUDGE_DEMO_RENDER_DEPLOYMENT.md` instructions that recommend a paid persistent disk. The committed Render configuration uses the Free web-service plan, no paid database or disk, and replay-only mode by default. Public documentation does not verify a zero-charge guarantee for the owner’s Groq account, so this deployment does not configure a provider key or enable live requests.

## What this deployment does

- Runs the existing judge demo and its existing Phase 6 human benchmark, combined human scores, and adjudications.
- Keeps live requests disabled in the committed configuration. If the owner later verifies acceptable account-level cost controls, a server-side key and explicit confirmation flag can enable one fixed PM01 / C01 prototype request through Groq and the pinned `openai/gpt-oss-20b` model. The app limits requests to three per UTC day, caps output at 512 tokens, sets runner retries to zero, and never falls back to a paid provider or model.
- Offers `DEMO_REPLAY`, which reads and displays the existing genuine FS-0001 record. It does not call a provider or create a new assessment.
- Keeps raw runner records, provider output, and the execution-control audit file off public HTTP routes.
- Does not authorize Phase 7 or its 528-row matrix.

## Deploy on Render Free

1. The deployment source includes the curated genuine FS-0001 replay at `results/prototype_pilot_02/fs0001_demo_replay.json`. It is derived from the existing execution and carries the original execution-record SHA-256 in provenance; the app verifies the curated artifact hash before serving it. The raw `executions.jsonl` with provider response remains private and is not included in the public deployment source. If the curated artifact is missing or altered, `/api/demo-replay` fails closed; no replacement assessment is generated.
2. In Render, create a **Web Service** from the repository and select the **Free** instance type. Do not add a disk, database, or paid service.
3. Use the repository `render.yaml` Blueprint. It sets `plan: free`, builds with `pip install .`, starts with `python judge_demo.py`, and checks `/healthz`.
4. Deploy without adding `GROQ_API_KEY`. The Blueprint keeps `BTB_GROQ_FREE_PLAN_CONFIRMED=no`, so the app offers replay and does not call a provider. Do not enable live requests unless the owner has a verified zero-charge guarantee for the account and model.
5. The service can take about a minute to wake after idle time on Render Free.
6. Verify `/healthz`, the candidate evidence panel, the human benchmark panel, and the replay button. Do not use a live request as a billing test.

## Environment variables

| Variable | Default in `render.yaml` | Meaning |
|---|---:|---|
| `BTB_OPERATING_MODE` | `FREE_ONLY` | Only supported operating mode; other values fail startup. |
| `BTB_FREE_DAILY_REQUEST_LIMIT` | `3` | App-level UTC-day limit, configurable from 1 through 10. |
| `BTB_FREE_OUTPUT_TOKEN_CAP` | `512` | Per-request output cap, configurable from 64 through 512. |
| `BTB_JUDGE_COOLDOWN_SECONDS` | `60` | Minimum delay between attempts. |
| `BTB_JUDGE_DATA_DIR` | `/tmp/breakthebias-judge-demo` | Private ephemeral SQLite and raw-run directory. |
| `BTB_JUDGE_COOKIE_SECURE` | `1` | Secure CSRF cookie behind Render HTTPS. |
| `BTB_GROQ_FREE_PLAN_CONFIRMED` | `no` | Set to `yes` only after verifying this Groq organization is on Free and the pinned model is available under that plan. |
| `GROQ_API_KEY` | Manually supplied secret, optional | Server-side key only. Never place it in source, browser code, or a public issue. |
| `PORT` | Supplied by Render | HTTP listen port. |

The app does not accept provider, model, candidate, command, or path parameters from judges. Provider and model remain pinned in existing project code. No other provider is selected if Groq is unavailable.

## Set up Groq without spending money

1. Create or use a Groq account that remains on its Free plan. Do not add a payment method, enable a paid plan, or upgrade for this demo.
2. Check the Groq console's current model access and organization-specific rate limits for `openai/gpt-oss-20b`. Groq documents that exact limits can vary by organization; do not assume a published ceiling guarantees availability.
3. Create an API key only if the Free plan exposes this model to the account. Add it to Render as the secret `GROQ_API_KEY`; do not share it with judges. Keep `BTB_GROQ_FREE_PLAN_CONFIRMED=no` until the account and model access have been checked; then set it to `yes` to enable live requests.
4. The app's stricter cap is three live attempts per UTC day and at most 512 generated output tokens per request. Failed requests count against the app limit. Automatic retries are disabled.
5. If Groq returns a rate/quota/access error, if credentials are absent, or if free access otherwise fails, no paid provider/model is attempted. The interface offers the existing FS-0001 replay instead. The owner must not upgrade to make the button work.

Groq's GPT-OSS 20B model page lists usage pricing, so zero cost depends on using only actual Free-plan access and never enabling paid usage. Verify the account's own plan and limits before setting the key. The confirmation variable is an owner-controlled deployment gate, not provider-side verification: Groq's API does not tell this app whether the account has later changed plans. If account-level status is uncertain, leave the gate at `no` and use replay. This app has no billing integration and cannot guarantee Groq's external account configuration.

## Ephemeral data and restart behavior

Render Free web services have an ephemeral filesystem. SQLite result records, daily counters, raw per-run JSONL, and private audit records under `/tmp` can be lost on spin-down, restart, or redeploy. Therefore:

- Newly generated live results may become unavailable after restart/spin-down/redeploy.
- The app's daily counter is local to that ephemeral store and also resets if Render discards it. The cap is enforced while its current store survives; it is not a durable cross-restart quota. The external Groq organization limits remain a second guard, but the app cannot promise they will prevent all account usage.
- The genuine FS-0001 replay remains available only when that existing source record is included in the deployed source tree. It is read-only and is not stored as a newly generated result.
- No records are sent to a paid database or persisted to a paid disk. Do not use this free configuration when durable new-result retention is required.

## Tests and safety properties

Automated tests use fake runner functions and local fixture data only; they do not call Groq. They cover the daily request cap, output cap, zero retries, replay provenance, missing replay behavior, no paid-provider fallback, and preservation of the existing human benchmark routes. `/healthz` reports mode and keeps `phase7_authorized` false.

Render free-plan behavior and Groq account limits can change. Recheck the provider console before enabling a key. No live Phase 7 execution is part of this deployment.
