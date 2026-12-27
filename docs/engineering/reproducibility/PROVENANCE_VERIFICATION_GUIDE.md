# Provenance Verification Guide

## Command

```powershell
python scripts/verify_reproducibility.py <manifest.json> --snapshot-dir <snapshot-dir> --output-jsonl <output.jsonl> --report <report.json>
```

## Statuses

- `VERIFIED`: required provenance and hashes validate.
- `VERIFIED_WITH_LIMITATIONS`: evidence availability is partial but no integrity failure is found.
- `INCOMPLETE_PROVENANCE`: required provenance is missing.
- `INTEGRITY_FAILURE`: a hash or artifact mismatch/corruption is found.

## Verification scope

The command verifies input/configuration/prompt/output hashes and manifest structure. It does not establish deterministic model behavior or replace human/independent evaluation.
