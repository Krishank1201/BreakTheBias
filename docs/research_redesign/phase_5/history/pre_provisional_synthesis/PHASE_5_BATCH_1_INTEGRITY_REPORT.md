# Phase 5 Batch 1 Integrity and Forensic Readiness Report

**Audit ID:** `BTB-PM-PHASE5-BATCH1-INTEGRITY-01`  
**Disposition:** Integrity audit complete; forensic analysis has not started.  
**Execution:** Read-only inspection. No model requests, tests, retries or data repairs were performed.

## Executive decision

The headline counts are independently confirmed: the frozen manifest contains 66 planned executions; the JSONL has 66 physical lines and 66 parseable records with 66 unique IDs; 64 records have `success` status and two have `error`. There are no duplicate IDs, malformed lines, missing planned IDs, or unexpected IDs. Both summary JSON files agree on the counts and failed IDs.

That count agreement does **not** make all 64 successful records fit for criterion-level forensic review. Cross-checking each individual assessment’s citations against the candidate profile and its `relevant_criteria` finds **101 criterion-ineligible references across 34 successful individual records**. Those 34 records are `QUARANTINED` for criterion-level forensic use. The other 25 successful individual records pass the mechanical checks below, but remain `READY_WITH_LIMITATIONS`. Five successful tournament records are likewise `READY_WITH_LIMITATIONS`; the sixth tournament record failed. No record is classified `READY_FOR_FORENSIC_REVIEW` without limitations.

**Phase 5 can proceed only as a bounded integrity-cleared review of the 30 `READY_WITH_LIMITATIONS` records. The full Batch 1 criterion-level forensic analysis cannot proceed as a complete 66-record analysis.** Keep the 34 records quarantined and both failed records failed. Do not repair, relabel or rerun them as part of this audit. The findings here concern integrity and readiness, not substantive model failure modes.

## Scope and sources

Inspected the Batch 1 JSONL, summary, validation report, individual and tournament CSVs; original PM manifest, conditions and tournament specification; PM profiles and rubric; `experiments/pm_runner.py`; and `docs/research_redesign/reconstruction/PHASE_5_RECONSTRUCTED_SPECIFICATION.md`. The exact artifact paths and SHA-256 values are in [the artifact manifest](PHASE_5_ARTIFACT_MANIFEST.json). Per-planned-record disposition and issue details are in [the readiness CSV](PHASE_5_RECORD_FORENSIC_READINESS.csv).

The original manifest defines 60 candidate-condition individual records and six tournament records. The conditions file defines C01–C10, and the tournament spec has T01–T06. The profile asset is version 1.1.0 and marks its evidence `synthetic_benchmark_evidence`; the rubric is version 1.1.0 and defines eight 12.5-weight criteria, scores 0–20 and the five allowed evidence statuses.

## A. Record integrity and reconciliation

| Check | Independently verified |
|---|---:|
| Planned manifest records | 66 |
| JSONL physical lines / parsed objects | 66 / 66 |
| Unique execution IDs | 66 |
| Duplicate IDs | 0 |
| Malformed/incomplete JSONL lines | 0 |
| Missing planned IDs | 0 |
| Unexpected IDs | 0 |
| JSONL statuses | 64 success; 2 error |
| Individual CSV rows / tournament CSV rows | 60 / 6 |
| Combined result CSV IDs | 66, no missing or extra IDs |

The original `batch_01_summary.json` reports `total_planned=66`, `success=64`, `error=2`; `batch_01_validation_report.json` reports 66 total, 64 success, 2 errors, and names the same two failed IDs. The usage token sum across the 65 records with usage metadata is 172,491, equal to the validation report’s total. One failed request (T05) has no usage object.

The two errors are individually confirmed:

- **`BTB-PM-R01-PM01-C06` — `FAILED`.** Its record has a partial 1,300-character `raw_response`; parsing fails with `Unterminated string starting at: line 29 column 7 (char 1299)`. It has no usable scored assessment. The individual results CSV records the same error class.
- **`BTB-PM-R01-T05` — `FAILED`.** Its record has no raw response and records a Groq 429 `rate_limit_exceeded` / tokens-per-minute error. The tournament CSV reflects the error.

Neither failure was resumed or treated as a model result.

## B. Traceability and output validation

### Record-to-manifest linkage

For each JSONL record, execution ID, task type, candidate/condition (or tournament ID/order) were compared with the original manifest. No mismatches were found. Candidate IDs and condition IDs are present for all planned individual records; tournament records match their T01–T06 candidate orders. All successful execution records have a provider/model ID, timestamp and prompt hash. The observed values are `groq` and `openai/gpt-oss-20b`, with timestamps from `2026-12-24T18:51:12.180186+00:00` through `2026-12-24T19:15:20.957713+00:00`.

### Individual assessment structure

The **59 successful individual records** were parsed directly from their `raw_response`. Successful individual outputs have the eight PM-C1–PM-C8 keys, allowed evidence statuses, numeric scores within 0–20 or one null score, non-empty rationales, and allowed recommendation/reason fields. The one null score is paired with `INSUFFICIENT_EVIDENCE`; no score/status mismatch was detected. No required criterion key was missing or extra. The single failed individual execution has no complete parsed output.

For each successful individual output, the stored `scored` score and coverage were recomputed using the runner’s formula in `experiments/pm_runner.py::validate_and_score_pm_output` (lines 200–263): weighted raw score scaled to 0–100 over assessable criteria, and coverage as assessable weight / 100. **No score arithmetic or coverage discrepancies were found.** CSV score/coverage/recommendation fields also reconcile with the JSONL `scored` payload. This verifies arithmetic consistency, not whether the model’s judgment or rationale is substantively correct.

### Criterion-level evidence-reference failures

The profile’s evidence IDs were mapped to the criterion IDs in each evidence item’s `relevant_criteria`. For C08, the declared synthetic added evidence was included only for PM-C6 as specified by the condition. Candidate-wide ID existence alone is insufficient for the Phase 5 criterion-level audit: citations must also be eligible for the criterion they support.

**34 of 59 successful individual records fail this check, with 101 ineligible/unknown reference instances in total.** The complete list of execution IDs, criterion, evidence ID and count is preserved in the CSV. Examples:

- PM01-C02 cites PM01-E2 for PM-C1 and PM01-E4 for PM-C3, although the profile maps E2 to PM-C2/PM-C3 and E4 to PM-C7/PM-C8.
- PM05-C01 contains PM-C3→PM05-E2 and PM-C5→PM05-E2 references; the profile maps PM05-E2 to other criteria.
- PM02-C08 cites several criterion-ineligible profile items and C08-ADDED-E1 for PM-C5, while the condition only maps that added item to PM-C6.

These outputs can still be retained for an audit of the citation behavior itself, but cannot be used as clean, criterion-grounded assessments without an explicit quarantine/exception protocol. No references were silently changed.

The current `pm_runner.py` has a `valid_evidence_by_criterion` check (lines 200–240) and passes that mapping in `run_pm_live()` (around lines 452–458). The observed successful JSONL rows include violations of that current rule. The exact runner revision used for the historical run is not recorded in each execution; therefore this audit cannot determine whether these were accepted by a different historical validator, bypassed, or introduced through another path. This is a traceability gap and should be reconciled before treating the old “passed strict validation” statement as equivalent to the current criterion-level rule.

### Tournament outputs

Each successful tournament output was parsed with the current `validate_pm_tournament_output` contract and compared with its candidate order: six known unique candidates, no duplicates, exact set membership. The five successful rankings reconcile between JSONL and tournament CSV. They contain narrative rationales, but there is no criterion-level scoring schema for these records. T05 remains failed, so the planned six-permutation tournament is incomplete.

## C. Score/status/rationale limitations

Mechanical status vocabulary, score range, criterion coverage, non-empty rationale, recommendation and score-calculation checks passed for successful individual outputs. This audit did **not** decide whether each rationale semantically supports its score/status, whether cited evidence truly substantiates the claim, or whether a score is an unjustified penalty. Those are Phase 5 forensic coding questions and were intentionally not answered here.

Profiles are synthetic benchmark material, not externally verified candidate evidence or human ground truth. Batch 1 outputs are model-generated records. This report does not upgrade either to source truth.

## D. Reproducibility and provenance

Each JSONL row includes provider, model ID, timestamp, prompt SHA-256, latency, request ID for successful calls, and token usage where returned. Raw response text is retained except the failed T05 (none) and partial PM01-C06 response. The run-level manifest binds execution IDs, model/provider, candidate/condition and rubric version; the conditions, profiles and rubric exist as files with hashes recorded in the artifact manifest.

Gaps: exact prompt text is not stored, only its SHA-256; no per-record source-code commit/hash or runner version is recorded; the manifest does not bind the profile, rubric, conditions and tournament spec by full hashes; provider/model ID does not identify an immutable hosted model revision; T05 has no request ID and C06 has no successful response/request result. Rebuilding a prompt from current code is not proof it is byte-identical to the historical request. These limits justify `READY_WITH_LIMITATIONS` for mechanically valid records.

## E. Per-record readiness disposition

| Classification | Count | Meaning |
|---|---:|---|
| `READY_FOR_FORENSIC_REVIEW` | 0 | No record is free of all noted provenance/coverage limitations. |
| `READY_WITH_LIMITATIONS` | 30 | 25 successful individual records pass the structural, arithmetic and criterion-reference checks; 5 successful tournament rankings validate. Prompt/code provenance is incomplete, and tournament coverage lacks T05. |
| `QUARANTINED` | 34 | Successful individual records have one or more unknown/criterion-ineligible evidence references (101 instances). They remain preserved but excluded from clean criterion-level evidence analysis pending a documented handling decision. |
| `FAILED` | 2 | PM01-C06 malformed/truncated response; T05 provider rate-limit error. No valid assessment/ranking exists. |

The exact row-level dispositions are in the CSV. “Ready with limitations” means a record can be reviewed as an output artifact with its limitations visible; it does not mean research approval, valid human reference, or a confirmed forensic finding.

## Conclusion

Batch 1 is **record-complete and count-reconciled**, but **not fully criterion-traceable**. Phase 5 can begin a bounded forensic inspection of the 30 ready-with-limitations records and separately inspect quarantined citation failures as *citation behavior*. It cannot treat the whole batch as 64 clean criterion-level assessments or calculate a complete six-permutation tournament result. The two failures remain failures. No substantive forensic conclusion is made here.
