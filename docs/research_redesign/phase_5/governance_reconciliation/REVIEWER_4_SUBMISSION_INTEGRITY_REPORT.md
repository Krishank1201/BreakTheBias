# Reviewer 4 Submission Integrity and Phase 5 Governance Reconciliation

## Scope and guardrails

This is a read-only reconciliation of existing review submissions, source evidence, Git history, and governance records. It does not adjudicate any disagreement, certify reviewer independence, change historical results, or authorize execution.

- Branch / HEAD: `main` / `eeb18250f5ab66bf686ee92073cb3928ca2a828e`
- Reviewer 4 submission: 200 rows, 200 unique case IDs.
- Eligible executions represented: 25; candidates: 6; criteria: 8; conditions: 9.
- Input checks: PASS; source errors recorded: 0.
- Reviewer 4 source citations: resolved to candidate-local conditioned evidence and mapped to the reviewed criterion, as independently checked by this package and the existing read-only submission validator.
- Structural validity is not substantive correctness, reviewer qualification, independence, acceptance, or ground truth.

## Reviewer 4 submission review

The existing validator returned `PASS_STRUCTURALLY_VALID` for 200 unique IDs, correct candidate/execution/condition/criterion mappings, valid judgment fields, required explanations, populated attestation metadata, and evidence references that resolve to the conditioned source packet and criterion. Its explicit limitation is that it does not independently verify identity, professional qualification, institutional independence, or research-lead acceptance.

The repository's separate Reviewer 4 attestation document is a blank template. The completed CSV contains self-reported metadata/attestation fields; those assertions are not independent identity or qualification verification. The onboarding checklist remains `NOT_VERIFIED` for all ten prerequisites. H1/H2/H3 are repeated passes by the same individual, not three independent reviewers. The submission is therefore described as a separately submitted R4 stream; the person's distinct identity and independence remain unverified.

See `REVIEWER_4_IDENTITY_QUALIFICATION_MATRIX.csv` for each requirement and its source-backed status. No personal name or unsupported credential claim is repeated here.

## Judgment distributions

| Stream | JUSTIFIED | PARTIALLY_JUSTIFIED | Rows |
|---|---:|---:|---:|
| H1 | 59 | 141 | 200 |
| H2 | 58 | 142 | 200 |
| H3 | 67 | 133 | 200 |
| R4 | 111 | 89 | 200 |

H1/H2/H3 are within-person repeats; R4 is a separately submitted stream with independence not verified. AI-generated advisory judgments are excluded from this human-source recalculation.

## Source-recalculated exact-label agreement

| Pair | Matched | Agree | Disagree | Agreement |
|---|---:|---:|---:|---:|
| H1 / H2 | 200 | 199 | 1 | 99.50% |
| H1 / H3 | 200 | 144 | 56 | 72.00% |
| H1 / R4 | 200 | 142 | 58 | 71.00% |
| H2 / H3 | 200 | 145 | 55 | 72.50% |
| H2 / R4 | 200 | 143 | 57 | 71.50% |
| H3 / R4 | 200 | 136 | 64 | 68.00% |

- All four labels equal: 111/200.
- H1/H2/H3 agree and R4 differs: 33/200.
- R4 differs from each of H1, H2, and H3: 33/200.
- H1/H2/H3 vary and R4 matches at least one earlier pass: 56/200.

The CSV outputs include pairwise comparisons by candidate, condition, and criterion; six-component all-four agreement; and full 6-by-6 transition counts including zero cells. These are descriptive agreement statistics, not correctness, consensus, causation, or independent inter-rater reliability. No majority vote is used.

## Historical manifest/hash findings

The closure manifest's Reviewer 4 manifest hash `10d5...` / 3,741 bytes is the exact CRLF representation of the original Reviewer 4 manifest in commit `b481e38a...`; its Git LF blob is distinct. A later manifest version committed at current HEAD (`6b99d7d...`) pins the later runner `322...` and has a different CRLF hash. The current modified worktree manifest now pins runner `0462ec7c9cc13cbf08770c5306571cadf06e9c20c4ebc0d5a08ce35bc3b29ec8` / 24601 bytes and has worktree hash `417778c288e7d1ec032730a85be304797f454f095d0433d3ba0017c43b91aa1d`. It differs from both the historical closure dependency and current HEAD. The current runner bytes match the CRLF rendering of the current HEAD runner, but that does not make the worktree manifest update part of the historical Reviewer 4 review.

The prior provenance report is preserved. Its `322...` / `1f747...` values describe the intermediate/current-HEAD manifest snapshot; they do not describe the current modified worktree manifest. The prior narrative calls that 322... change uncommitted, while current Git HEAD contains the 322... manifest version. This is recorded as a point-in-time provenance inconsistency, not silently corrected.

The closure manifest expects the Phase 5 completion audit to be 6449 bytes with SHA-256 `e5ed00f1864afb4af1a22fe2f800ec6272e5d6c0f9ffc59f067f8e06ff2ab2b2`. The current worktree and HEAD audit bytes are 6,448 bytes with SHA-256 `531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb`. A scan of all local Git objects found no 6,449-byte blob with the expected SHA-256. The cause and expected content remain unresolved. Neither historical manifest nor audit was changed.

Full byte bases, hashes, sizes, commit references, and search results are in `HISTORICAL_HASH_RECONCILIATION.csv` and `HISTORICAL_PROVENANCE_INVESTIGATION.md`.

## Governance status and pending human decisions

- Phase 5: `OPEN`.
- Phase 6: `PREPARATION_ONLY`.
- Phase 7: `UNAUTHORIZED`.
- `execution_authorized`: `false`.
- Reviewer qualification/identity independence and lead acceptance: pending.
- PM03-C10 / PM-C6 adjudication: separate blocker, pending.
- 101 quarantine issue dispositions / 34 execution dispositions: separate blocker, pending.
- No closure tracker row was changed; no blocker was marked resolved.
- No live model/provider call, experiment, rerun, score change, or output mutation was performed.

Human decisions remain with the designated research lead and authorized reviewer(s). Passing structural checks does not close Phase 5.
