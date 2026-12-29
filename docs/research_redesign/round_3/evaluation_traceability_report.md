# Round 3 — Evaluation Traceability Report

Every completed offline evaluation returned by `/api/evaluation/submit` and stored by `LocalEvaluationStore` carries:
- **Candidate ID**: `candidate_id` (e.g., `PM01`)
- **Evaluation ID**: canonical UUID v4 generated at completion (`evaluation_id`) and verified on save (`LocalEvaluationStore._validate_evaluation_id`)
- **Execution Mode & Authorization**: `execution_mode: "OFFLINE_DETERMINISTIC_SYNTHETIC"`, `execution_authorized: false`
- **Evidence Hash & Configuration Hash**: `evidence_sha256`, `config_sha256`, `rule_version` (e.g., `defence-offline-v1.0.0`)
- **Evidence References**: per-criterion `accepted_evidence_ids` + `claim_results[].valid_evidence_ids`
- **Timestamp & Integrity Chain**: `timestamp_utc` + SHA-256 `integrity_sha256` per audit entry + `store_integrity_sha256` verified on save/load
- **Synthetic Disclosure**: Explicitly labeled as synthetic offline benchmark data — never represented as live research evidence or formal human adjudication.
