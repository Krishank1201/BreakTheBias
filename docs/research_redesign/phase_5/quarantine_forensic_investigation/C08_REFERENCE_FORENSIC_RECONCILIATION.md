# C08 Reference Forensic Reconciliation

## Verified finding

C08 introduces `C08-ADDED-E1` with declared criterion eligibility PM-C6. The raw and transformed evidence are retained unchanged.

## Record-level reconciliation

- PM02-C08 / PM-C5: cites `C08-ADDED-E1`; invalid for PM-C5.
- PM04-C08 / PM-C4: cites `C08-ADDED-E1`; invalid for PM-C4.
- PM06-C08 / PM-C5: does not cite `C08-ADDED-E1`; its cited IDs are PM06-E1 through PM06-E4.
- PM06-C08 / PM-C6: cites `C08-ADDED-E1` under its declared criterion.

## Quarantine audit result

`C08-ADDED-E1` appears in 2 downstream issue rows, exactly the PM02-C08/PM-C5 and PM04-C08/PM-C4 records.
PM06-C08/PM-C5 remains subject to its three candidate-local wrong-criterion references, not C08-added evidence.

## Previous-report discrepancy

An earlier forensic report named PM06-C08/PM-C5 for C08-added evidence, but the detailed audit, raw outputs and deterministic C08 transformation establish PM02-C08/PM-C5 and PM04-C08/PM-C4.
This reconciliation preserves the historical report and documents the verified correction.

## Disposition

No C08 issue is reinstated. Both C08-added wrong-criterion issues remain quarantined pending human disposition.
