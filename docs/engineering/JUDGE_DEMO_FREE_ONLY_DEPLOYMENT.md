# BreakTheBias judge demo — offline Render Free deployment

The public judge demo evaluates the fixed PM01 synthetic profile using a deterministic Python rule engine. It reads the repository's candidate evidence and eight-criterion PM rubric, validates evidence ownership and relevance with the existing offline defence validators, and submits criterion records to the project's existing scorer. The scoring rules are explicit prototype cues, not validated research findings. New runs are not AI-generated.

## What the service does

- `POST /api/run` computes a new result locally without Groq, another provider, an API key, or an internet request. Each successful run receives a new UUID and UTC timestamp and is saved to the existing local SQLite result store.
- Results show all eight criteria, rubric anchor, evidence references, status, rationale, equal-weight overall score, coverage, recommendation, and hashes/version provenance. Unsupported criteria abstain as `INSUFFICIENT_EVIDENCE`; missing evidence is never changed to zero.
- `GET /api/demo-replay` remains a separate read-only display of the genuine FS-0001 result. Its pinned artifact integrity check remains in place; the historical result is not used as a new assessment.
- Existing Phase 6 human reviewer assessments, combined scores, attributions, adjudications, and evidence-matched comparisons remain separate and unchanged. The benchmark does not represent reviews of newly generated assessments.
- Phase 7 authorization remains false. The prototype does not execute the research matrix.

## Deploy on Render Free

1. Create a Render Web Service from the repository and select the Free instance type. Do not attach a paid disk or database.
2. Use the repository `render.yaml` Blueprint. It sets `plan: free`, installs the project without optional provider dependencies (`pip install --no-deps .`), runs `python judge_demo.py`, and checks `/healthz`. Render supplies `PORT`; the app binds to it.
3. Do not add API keys or provider variables. `BTB_OPERATING_MODE` is fixed to `OFFLINE_ONLY`.
4. After deploy, check `/healthz`, the candidate evidence panel, the human benchmark panel, run a synthetic assessment, open its result, and separately open the FS-0001 replay.

## Environment variables

| Variable | Blueprint value/default | Purpose |
|---|---:|---|
| `BTB_OPERATING_MODE` | `OFFLINE_ONLY` | The app rejects other modes. |
| `BTB_OFFLINE_DAILY_REQUEST_LIMIT` | `3` | Per-instance UTC-day request cap, 1–100. |
| `BTB_JUDGE_COOLDOWN_SECONDS` | `60` | Minimum delay between assessment attempts. |
| `BTB_JUDGE_DATA_DIR` | `/tmp/breakthebias-judge-demo` | Local SQLite result store and throttle state. |
| `BTB_JUDGE_COOKIE_SECURE` | `1` | Secure CSRF cookie behind HTTPS. |
| `BTB_JUDGE_SESSION_SECRET` | optional | Stable CSRF signing secret; if omitted, generated on startup and sessions reset on restart. |
| `PORT` | supplied by Render | HTTP port. |

No Groq environment variable is read by the judge app. The Render build does not install provider extras. No hosted database, paid service, or external inference API is used.

## Persistence and limits

Render Free has ephemeral local storage. Newly generated results and the daily request counter may be lost on restart, spin-down, or redeploy. The counter is a convenience throttle, not a durable global quota. The checked-in synthetic profile, rubric, human benchmark source files, and genuine replay are read-only inputs. Do not rely on fresh results being durable.

## Honest scope

`OFFLINE_RULE_BASED_PROTOTYPE` is a deterministic cue-to-rubric-anchor mapping using representative values from the project's prototype score bands. The source rubric is provisional and qualitative, so these numerical mappings are transparent engineering choices, not an approved or validated scoring model. Results do not constitute hiring decisions, formal research results, reviewer agreement, or Phase 7 execution.
