# Experiment Provenance Schema

## Run manifest

- `manifest_type`
- `manifest_version`
- `experiment_id`
- `run_id`
- `execution_authorized`
- `repeat_count`
- `software`
- `model`
- `inputs`
- `configuration_sha256`
- `prompt_snapshots`
- `executions`
- `integrity`

## Prompt snapshot

- experiment/run/execution identity
- repeat index
- prompt template ID and version
- system prompt
- user prompt
- rendered prompt
- evidence input snapshot and hash
- system/user/rendered prompt hashes

## Execution record

- experiment/run/execution/candidate/condition/criterion/repeat identity
- provider/model/version/endpoint/generation parameters
- timestamps/duration/retry count
- prompt hash
- raw response
- output hash
- provider status
- parsing and validation status
- error classification
- secrets redacted

## Integrity rule

Matching hashes verify input and artifact integrity. They do not prove deterministic model behavior or output equality.
