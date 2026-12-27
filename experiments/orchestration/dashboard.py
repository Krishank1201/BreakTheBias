"""Read-only dashboard state for workflows."""
from __future__ import annotations

from typing import Any


def workflow_dashboard_state(
    workflow_id: str,
    state: str,
    plan: dict[str, Any] | None,
    checkpoint: dict[str, Any] | None,
) -> dict[str, Any]:
    plan = plan or {}
    checkpoint = checkpoint or {}
    executed = len(checkpoint.get("completed_execution_ids", []))
    pending = len(checkpoint.get("pending_execution_ids", []))
    failed = len(checkpoint.get("failed_execution_ids", []))
    total = int(plan.get("expected_execution_count", executed + pending + failed))
    return {
        "workflow_id": workflow_id,
        "state": state,
        "planned_tasks": total,
        "completed_tasks": executed,
        "pending_tasks": pending,
        "failed_tasks": failed,
        "execution_authorized": False,
        "provider_calls_allowed": False,
        "provenance_status": "PLANNED" if plan else "MISSING",
    }
