"""Checkpoint recovery without live execution."""
from __future__ import annotations

from .checkpoint import create_checkpoint


def resume_checkpoint(checkpoint: dict, execution_authorized: bool = False) -> dict:
    if execution_authorized:
        raise ValueError("Execution authorization must be absent in this offline orchestrator")
    completed = set(checkpoint.get("completed_execution_ids", []))
    failed = set(checkpoint.get("failed_execution_ids", []))
    pending = set(checkpoint.get("pending_execution_ids", []))
    return create_checkpoint(
        workflow_id=checkpoint["workflow_id"],
        state="BLOCKED",
        execution_ids=completed | failed | pending,
        completed_ids=completed,
        failed_ids=failed,
        partial_outputs=checkpoint.get("partial_outputs", {}),
        retry_history={
            **checkpoint.get("retry_history", {}),
            "resume_attempt": "BLOCKED_NO_AUTHORIZATION",
        },
        provenance=checkpoint.get("provenance", {}),
    )
