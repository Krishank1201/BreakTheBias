"""Audit-log helpers for orchestration state and provider-call safety."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def audit_event(
    workflow_id: str,
    event_type: str,
    *,
    state: str,
    execution_authorized: bool = False,
    provider_calls_allowed: bool = False,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if execution_authorized:
        raise ValueError("Audit logger cannot authorize execution")
    if provider_calls_allowed:
        raise ValueError("Audit logger cannot enable provider calls")
    return {
        "workflow_id": workflow_id,
        "event_type": event_type,
        "state": state,
        "timestamp": utc_now(),
        "execution_authorized": False,
        "provider_calls_allowed": False,
        "details": details or {},
    }
