# Six-Minute Demo Script

## 0:00–0:40 — Purpose and boundaries

“Break the Bias is an engineering prototype for examining decision integrity in LLM-assisted hiring assessments. Today is a local, read-only demonstration. Candidate profiles and evidence are synthetic fixtures; the research records shown were already present. Nothing in this walkthrough makes a provider call or runs a new experiment.”

Point out the status banner: Phase 5 is open, Phase 6 is preparation-only, and Phase 7 is unauthorized.

## 0:40–1:30 — Architecture and overview

“The dashboard reads repository-backed records and registries, presents them through a loopback-only HTTP service, and does not expose an execution route. Separate PM/provider code exists, but live attempts are guarded by the shared Phase 7 gate.”

Show overview totals. Clarify that 66 planned, 64 successful, and 2 error are existing records, not today's activity.

## 1:30–2:40 — Candidate, criterion, and evidence

Select PM01 and expand its recorded C01 output. Show the example score `82.5`, recommendation `ADVANCE`, and eight criterion assessments with their evidence status, references, and rationale.

“This is a recorded output in the repository. It was not computed during this demo and is not a hiring recommendation. The PM01-E1 evidence shown in the explorer is synthetic benchmark evidence.”

Search `PM01-E1` in Evidence Explorer. Point to its criterion mapping, source type, attribution, and verification state. Demonstrate the filtered no-match empty state and clear it.

## 2:40–3:25 — Analytics and separation

Show historical analytics without claiming new research. Explain that 25 eligible executions / 200 criterion records and 34 quarantined executions / 101 issues are maintained as distinct sets. The quarantine section is not eligible evidence; no human disposition was completed in this audit.

## 3:25–4:15 — Stress and cross-model preparation

Open Stress Testing and show all 13 definitions are `NOT_EXECUTED`.

“These are test plans, not observations. No stress experiment was run.”

Open Cross-Model. Explain that the registry is `PROPOSED_NOT_EXECUTED`; it contains no executed comparisons or result values. The screen's current counters show zero proposed comparison records and zero executed comparisons.

## 4:15–5:00 — Orchestration and authorization

Show the five workflow types marked blocked and provider calls disabled.

“The shared execution gate remains false. Retry, resume, adapters, and runner entry points are covered by mocked authorization tests. We have not attempted a live call.”

## 5:00–5:45 — Provenance

Open Provenance. Explain that hashes can be present without verification, historical prompt snapshots may be unavailable, and Batch 1 does not bind each execution to an exact runner revision. The Reviewer 4 and dependent closure hash mismatch remains unresolved pending human approval.

## 5:45–6:15 — Honest close

“The prototype demonstrates offline browsing, filtering, evidence traceability, governance visibility, and execution blocking. It does not establish research completion, independent human validation, Phase 5 closure, or authorization for new experiments. The full suite still has one known historical integrity failure, and the supported Python environment has not been tested end-to-end.”
