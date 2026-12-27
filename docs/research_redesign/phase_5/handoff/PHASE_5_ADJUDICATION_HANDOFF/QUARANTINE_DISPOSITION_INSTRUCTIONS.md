# Quarantine Disposition Instructions

## Scope

Review all 101 reference issues individually, retaining IDs `QI-001`–`QI-101`, and use the 34-execution index to check execution-level coverage. These records are currently quarantined and excluded from the eligible 200 criterion-level rows. The C08 investigation is supporting context for the historical summary discrepancy only; it does not resolve the actual reference issues or dispose of QI-036/QI-043.

## Required review

For every row, verify the raw execution and candidate/condition-specific evidence mapping. Confirm the cited evidence ID, criterion under which it was cited, evidence's declared `relevant_criteria`, whether the evidence exists in the original and condition-transformed profile, and the condition's mapping where relevant. Preserve the packet's source references and exact mapping even when reaching a disposition.

Use the blank `human_disposition` field to record one supported outcome: recoverable mapping or interpretation issue; genuine criterion-ineligible reference; unresolvable source or attribution issue; or exclusion from criterion-level analysis. State the facts and source references in `human_disposition_rationale`. Record `responsibility_attribution_model_vs_pipeline` only when the evidence supports attribution; otherwise state unknown/unresolved. Fill reviewer and UTC timestamp fields only on the returned human-completed copy. Do not make a disposition solely from a mechanism label or the C08 discrepancy note.

## Execution-level handling and recovery control

Use the 34-row execution index to confirm that every affected execution remains represented. Do not infer an execution-level decision by counting issue labels. Any proposed execution recovery must name the affected issue IDs, justify the source-to-criterion mapping, and undergo separate validation against raw JSONL, original and transformed profile, condition definition, rubric, and the complete execution output. Keep the execution excluded from the eligible 200 until a separate versioned approval records the validated disposition. This handoff itself cannot authorize recovery.

Keep unresolved items unresolved. Do not alter source packets, submissions, AI assessments, raw outputs, historical reports, or the eligible comparison. Return a separately named and dated completed copy; preserve this blank template as the master. Phase 5 remains open pending review and subsequent validation.
