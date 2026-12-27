# Reproducibility Architecture

## Scope

The reproducibility subsystem preserves future experiment inputs and outputs. It does not execute models and does not alter historical research records.

## Components

- `experiments/reproducibility.py`: prompt snapshots, hashes, run manifests, repeat IDs, duplicate prevention and verification.
- `scripts/verify_reproducibility.py`: offline manifest and artifact verification CLI.
- Future runner integration: prompt snapshots and execution records may be appended to manifests.

## Data flow

1. Freeze prompt template and evidence input.
2. Render the exact prompt.
3. Save the immutable prompt snapshot.
4. Hash candidate, evidence, rubric, condition and configuration inputs.
5. Capture Git/software provenance.
6. Append execution/response/validation records.
7. Run offline verification.

## Authorization

Engineering implementation is separate from research execution. Every run manifest has `execution_authorized=false`. The existing Phase 7 gate and research approvals remain mandatory.
