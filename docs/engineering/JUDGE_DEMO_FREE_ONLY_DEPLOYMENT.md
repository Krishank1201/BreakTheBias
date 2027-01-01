# BreakTheBias judge demo deployment

The judge demo uses Gemini as its primary assessment provider only when the server process has `GEMINI_API_KEY`. Without that variable, it uses the deterministic offline rule-based prototype. A Gemini authentication, quota, network, or output-validation failure produces an explicitly labelled offline fallback result with only the error category recorded. The browser never receives the key. Both methods assess the fixed PM01 synthetic candidate against the repository's existing eight-criterion PM rubric; Gemini results are validated by the existing PM runner and defence evidence checks.

## Deploy on Render Free

1. Create a Render Web Service for this repository and select the Free plan. Keep the checked-in `render.yaml` Blueprint.
2. In Render's service environment settings, add `GEMINI_API_KEY` as a secret. Do not put the key in `render.yaml`, source files, browser storage, build arguments, or logs. If no key is configured, the app remains usable with the offline rule engine.
3. Keep `BTB_OPERATING_MODE=GEMINI_PRIMARY_WITH_OFFLINE_FALLBACK`. Render supplies `PORT`; the configured start command is `python judge_demo.py` and the health check is `/healthz`.
4. No Groq key, database, paid Render disk, or other provider is required. The SQLite result and usage stores are local and ephemeral on Render Free; newly generated evaluations, throttling counts, and usage rows can be lost after restart, spin-down, or redeploy. FS-0001 and the Phase 6 benchmark remain read-only repository inputs.

## Server environment variables

| Name | Blueprint/default | Purpose |
|---|---:|---|
| `GEMINI_API_KEY` | unset | Optional server-side credential. If present, Gemini is primary. If absent, the offline fallback runs. Configure it as a secret only. |
| `BTB_OPERATING_MODE` | `GEMINI_PRIMARY_WITH_OFFLINE_FALLBACK` | Fixed app mode; Phase 7 authorization remains false. |
| `BTB_GEMINI_DAILY_REQUEST_LIMIT` | `3` | Per-instance daily attempt limit, accepted range 1–100. |
| `BTB_GEMINI_MAX_OUTPUT_TOKENS` | `2048` | Output token cap, accepted range 256–4096. |
| `BTB_GEMINI_TIMEOUT_SECONDS` | `25` | Provider request timeout, accepted range 1–60. |
| `BTB_JUDGE_COOLDOWN_SECONDS` | `60` | Minimum delay between requests. |
| `BTB_JUDGE_DATA_DIR` | `/tmp/breakthebias-judge-demo` | Local SQLite results, throttle state, and sanitized provider usage metadata. |
| `BTB_JUDGE_COOKIE_SECURE` | `1` | Secure CSRF cookie behind HTTPS. |
| `BTB_JUDGE_SESSION_SECRET` | optional | Stable CSRF signing secret; if omitted, sessions reset on restart. |
| `PORT` | supplied by Render | HTTP port. |

The backend fixes the model to `gemini-3.8-flash`, requests JSON Schema output, sets temperature to zero, and performs no retry. It logs only provider/model, success or a classified error type, token usage when returned, and the timestamp. It does not store API keys, prompts, raw responses, or expose provider usage records through an HTTP route.

## Cost and data terms

Google's current model list marks `gemini-3.8-flash` as stable. The Gemini pricing page currently lists free-tier input and output as free of charge and paid-tier rates of $1.50 per million input tokens and $7.50 per million output tokens starting January 1, 2027. Free-tier requests may be used to improve Google products. Verify the actual project tier and terms in Google AI Studio before configuring a key. This code does not enable billing or create a Google project; application-side caps cannot guarantee zero cost if an operator supplies a key whose project has paid billing enabled. Do not configure a paid-billing key if the project must remain at zero cost.

If Google rejects the key, reports quota/rate limits, times out, or returns schema-invalid output, the interface reports the category and displays a new `OFFLINE_RULE_BASED_FALLBACK` result computed by the existing offline engine. It is not presented as Gemini output. No automatic retries occur. Removing the server key selects the offline rule engine directly without an attempted provider call.

## Prototype boundaries

- Gemini output is labelled `GEMINI_STRUCTURED_PROTOTYPE`, not a validated hiring decision or formal research result.
- The existing PM scoring validator, candidate evidence allowlist, attribution checks, and evidence-to-criterion map are applied before saving.
- `execution_authorized` remains false. The provider call is scoped to the existing `BTB-PM-PROTOTYPE-PILOT` prototype context and does not authorize Phase 7 or its matrix.
- The genuine FS-0001 replay remains a separate integrity-checked read-only display. Existing Reviewer 1/2 records, combined scores, adjudications, and compatibility-limited comparison remain separate.
- Render Free storage is ephemeral. Do not rely on newly created result records surviving service restarts.

Model references: [Google Gemini models](https://ai.google.dev/gemini-api/docs/models), [structured output](https://ai.google.dev/gemini-api/docs/structured-output), and [pricing](https://ai.google.dev/gemini-api/docs/pricing).
