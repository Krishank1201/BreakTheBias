# Reproducibility and Logging Audit
- **Manifest & Audit:** `experiments/final_validation/manifest.py` and `experiments/defence/schemas.py` (`AuditLogEntry`) support dataset/rubric/config SHA-256s, Git commit, UTC timestamps, raw responses, parsed outputs, and validation status.
- **Protected Historical Data:** `experiments/pm_round_01/batch_01/` and `results/audit/live_execution_attempts.jsonl` remain untouched.
