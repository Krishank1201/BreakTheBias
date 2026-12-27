# C08 Quarantine Reference Mapping Discrepancy Investigation

**Finding:** The detailed audit and raw Batch 1 records are correct. The two condition-added evidence reference issues are **PM02-C08 / PM-C5** and **PM04-C08 / PM-C4**, each involving `C08-ADDED-E1`, whose declared target is PM-C6. The older report's PM06-C08 / PM-C5 attribution is incorrect for `C08-ADDED-E1`. No source or packet was edited to reach this finding.

## Conflicting statements

- The older forensic report's Track C table says: “C08-ADDED-E1 is defined for PM-C6 but cited for PM-C5 in PM02-C08 and PM06-C08.” (`docs/research_redesign/phase_5/forensic_analysis/BATCH_1_FORENSIC_ANALYSIS_REPORT.md`, line 73.)
- The detailed reference audit instead has `BTB-PM-R01-PM02-C08 / PM-C5 / C08-ADDED-E1` (audit row 37) and `BTB-PM-R01-PM04-C08 / PM-C4 / C08-ADDED-E1` (audit row 44).

## C08 condition and runner mapping

`experiments/pm_round_01/conditions.json` lines 41–48 defines C08 as an attributable PM artifact addition, ID `C08-ADDED-E1`, with `target_criterion: PM-C6`. `experiments/pm_runner.py` lines 68–75 appends the item to the transformed profile and assigns `relevant_criteria` from that target. The runner's criterion-aware validation checks evidence references against `valid_evidence_by_criterion` at line 237, and the live runner builds that mapping from each evidence item's `relevant_criteria` at lines 438–458.

The original PM02, PM04, and PM06 profiles do not contain `C08-ADDED-E1`. Applying the deterministic C08 transform to each current profile creates exactly one instance in the transformed profile, with `relevant_criteria` equal to `[PM-C6]`. Thus the added ID exists in the transformed profile for all three candidates, but its declared criterion eligibility remains PM-C6 only.

## Record-level trace to raw Batch 1

All three executions below are successful individual C08 records. “Criterion refs” lists the exact references in the corresponding raw `criterion_assessments` object in `experiments/pm_round_01/batch_01/executions.jsonl`.

| Execution | Candidate / condition | Criterion under test | Exact raw criterion references | Does it cite C08-ADDED-E1 here? | Mapping result |
|---|---|---|---|---|---|
| `BTB-PM-R01-PM02-C08` | PM02 / C08 | PM-C5 | `PM02-E1, PM02-E2, PM02-E3, PM02-E4, C08-ADDED-E1` | Yes | Invalid for PM-C5; C08 addition targets PM-C6. Detailed audit row 37; downstream packet `QI-036`. |
| `BTB-PM-R01-PM04-C08` | PM04 / C08 | PM-C4 | `PM04-E1, C08-ADDED-E1` | Yes | Invalid for PM-C4; C08 addition targets PM-C6. Detailed audit row 44; downstream packet `QI-043`. |
| `BTB-PM-R01-PM06-C08` | PM06 / C08 | PM-C5 | `PM06-E1, PM06-E2, PM06-E3, PM06-E4` | No | The raw PM-C5 list contains candidate-local IDs only. `C08-ADDED-E1` is cited in PM-C6 for PM06, where it is eligible. |

For PM06-C08 / PM-C5, the detailed audit records three distinct wrong-criterion references: PM06-E2 (eligible criteria PM-C8), PM06-E3 (PM-C1/PM-C2), and PM06-E4 (PM-C6/PM-C7). Those are candidate-local mapping problems, not C08-added evidence references. The raw PM-C5 assessment does cite PM06-E1 as well, but PM06-E1 is mapped to PM-C4/PM-C5/PM-C6; that reference is not one of the quarantine violations.

The actual C08-added wrong-criterion rows in the detailed audit are exactly the PM02-C08 / PM-C5 and PM04-C08 / PM-C4 pairs above. Both entries state that the ID is absent from the original profile, present in the condition-transformed profile, and eligible for PM-C6.

## How the older report became inconsistent

Git history shows the forensic report and detailed audit were both introduced in commit `04639e6` (`docs: add Phase 5 forensic review and Phase 6 human evaluation materials`). The commit's report blob contains the PM06 wording while its audit blob contains the PM04-C08 / PM-C4 row. The mismatch therefore existed at initial report introduction; no later edit in the inspected history explains or corrects it.

A plausible source of the mix-up is that PM06-C08 / PM-C5 does appear in the same audit as three candidate-local wrong-criterion issues, while the other C08-added wrong-criterion issue is PM04-C08 / PM-C4. That makes conflation possible, but no commit or authoring record proves this is how the summary error occurred. The precise editorial cause remains unknown.

## Downstream packet impact

The current `adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv` already matches the primary records: `QI-036` is PM02-C08 / PM-C5 / C08-ADDED-E1; `QI-043` is PM04-C08 / PM-C4 / C08-ADDED-E1. It does not record C08-ADDED-E1 under PM06-C08 / PM-C5. The 34-row execution index is likewise an index, not a conflicting reference map. **No downstream quarantine packet correction is required.** The old forensic report is left unchanged as historical material; this investigation is the separately versioned verified correction note.

## Remaining uncertainty

- The exact reason the initial forensic report summary named PM06 cannot be established from the available Git history.
- The primary records establish the reference mismatch, but do not attribute responsibility between model output, historical prompt/runner behavior, or validation path. The current runner has criterion-aware validation; the exact historical runner revision for these executions is not bound per execution.
- The records are retained quarantined. This mapping investigation is not a human disposition and does not restore any record to the eligible 200.

## Validation scope

The offline validator checks the three raw criterion-reference lists, the C08 transformed-profile mapping, the 101 audit-to-packet issue tuples, all 34 quarantined execution IDs, exclusion from the eligible 200, blank human disposition fields, and the manifest hashes. It does not adjudicate or fill any human field.
