
"""Shared fail-closed gate and audit logging for live provider calls."""
from __future__ import annotations

import json
import os
import re
import subprocess
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from experiments.phase7_engineering import (
    Phase7ExecutionBlockedError,
    require_phase7_execution_authorized,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
AUDIT_LOG_PATH = Path(
    os.environ.get(
        "BTB_LIVE_EXECUTION_AUDIT_PATH",
        str(REPO_ROOT / "results" / "audit" / "live_execution_attempts.jsonl"),
    )
)

_EXECUTION_CONTEXT: ContextVar[dict[str, str]] = ContextVar(
    "live_execution_context", default={}
)
_PROTOTYPE_MODE: ContextVar[bool] = ContextVar(
    "prototype_live_execution_mode", default=False
)

PROTOTYPE_WORKFLOW_ID = "BTB-PM-PROTOTYPE-PILOT"


class LiveExecutionBlockedError(RuntimeError):
    """Raised when authorization is denied or cannot be verified."""

    def __init__(self, attempt_id: str, reason: str) -> None:
        self.attempt_id = attempt_id
        self.reason = reason
        super().__init__(
            f"Live execution blocked (attempt {attempt_id}): {reason}"
        )


@contextmanager
def live_execution_context(
    *,
    execution_id: str | None = None,
    workflow_id: str | None = None,
) -> Iterator[None]:
    context = {
        key: value
        for key, value in (
            ("execution_id", execution_id),
            ("workflow_id", workflow_id),
        )
        if value
    }

    token = _EXECUTION_CONTEXT.set(context)
    try:
        yield
    finally:
        _EXECUTION_CONTEXT.reset(token)


@contextmanager
def prototype_live_execution_context(
    *,
    execution_id: str,
    workflow_id: str,
) -> Iterator[None]:
    """Explicitly scope a live call to the prototype workflow."""

    if workflow_id != PROTOTYPE_WORKFLOW_ID:
        raise ValueError(
            "Prototype execution requires the approved prototype workflow ID."
        )

    context_token = _EXECUTION_CONTEXT.set(
        {
            "execution_id": execution_id,
            "workflow_id": workflow_id,
        }
    )
    mode_token = _PROTOTYPE_MODE.set(True)

    try:
        yield
    finally:
        _PROTOTYPE_MODE.reset(mode_token)
        _EXECUTION_CONTEXT.reset(context_token)


def _safe_identifier(value: str | None) -> str | None:
    if value is None:
        return None

    safe = re.sub(r"[^A-Za-z0-9._:/-]", "_", value)[:120]
    lowered = safe.lower()

    if any(
        marker in lowered
        for marker in (
            "secret",
            "password",
            "api_key",
            "gsk_",
            "AIza",
            "sk-",
        )
    ):
        return "[REDACTED]"

    return safe


def _software_revision() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return "UNAVAILABLE"

    return result.stdout.strip() or "UNAVAILABLE"


def _write_blocked_attempt(
    *,
    attempt_id: str,
    provider: str,
    model: str | None,
    reason: str,
) -> None:
    context = _EXECUTION_CONTEXT.get()

    event: dict[str, Any] = {
        "attempt_id": attempt_id,
        "execution_id": context.get("execution_id"),
        "workflow_id": context.get("workflow_id"),
        "requested_provider": _safe_identifier(provider),
        "requested_model": _safe_identifier(model),
        "authorization_outcome": "BLOCKED",
        "blocking_reason": reason,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "software_revision": _software_revision(),
    }

    AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    with AUDIT_LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, sort_keys=True) + "\n")


def authorize_live_execution(
    *,
    provider: str,
    model: str | None,
    execution_id: str | None = None,
    workflow_id: str | None = None,
) -> None:
    """Require Phase 7 authorization unless inside explicit prototype scope."""

    current_context = _EXECUTION_CONTEXT.get()

    if (
        _PROTOTYPE_MODE.get()
        and current_context.get("workflow_id") == PROTOTYPE_WORKFLOW_ID
    ):
        return

    attempt_id = str(uuid.uuid4())

    context = dict(current_context)

    if execution_id:
        context["execution_id"] = execution_id

    if workflow_id:
        context["workflow_id"] = workflow_id

    token = _EXECUTION_CONTEXT.set(context)
    reason: str | None = None

    try:
        try:
            require_phase7_execution_authorized()

        except Phase7ExecutionBlockedError:
            reason = (
                "Phase 7 authorization is absent or required "
                "research prerequisites are incomplete."
            )

        except Exception as exc:
            reason = (
                f"Authorization validation failed ({type(exc).__name__})."
            )

        if reason is None:
            return

        try:
            _write_blocked_attempt(
                attempt_id=attempt_id,
                provider=provider,
                model=model,
                reason=reason,
            )

        except OSError as exc:
            raise LiveExecutionBlockedError(
                attempt_id,
                "authorization denied and the blocked-attempt audit "
                "record could not be persisted",
            ) from exc

        raise LiveExecutionBlockedError(attempt_id, reason)

    finally:
        _EXECUTION_CONTEXT.reset(token)
