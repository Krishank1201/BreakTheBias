"""Workflow lifecycle states and transition validation."""
from __future__ import annotations

from enum import Enum


class WorkflowState(str, Enum):
    DRAFT = "DRAFT"
    VALIDATING = "VALIDATING"
    BLOCKED = "BLOCKED"
    READY = "READY"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    RECOVERING = "RECOVERING"
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_ERRORS = "COMPLETED_WITH_ERRORS"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


ALLOWED_TRANSITIONS = {
    WorkflowState.DRAFT: {WorkflowState.VALIDATING, WorkflowState.CANCELLED},
    WorkflowState.VALIDATING: {WorkflowState.BLOCKED, WorkflowState.READY, WorkflowState.FAILED, WorkflowState.CANCELLED},
    WorkflowState.BLOCKED: {WorkflowState.VALIDATING, WorkflowState.CANCELLED},
    WorkflowState.READY: {WorkflowState.QUEUED, WorkflowState.CANCELLED},
    WorkflowState.QUEUED: {WorkflowState.RUNNING, WorkflowState.BLOCKED, WorkflowState.CANCELLED},
    WorkflowState.RUNNING: {WorkflowState.PAUSED, WorkflowState.RECOVERING, WorkflowState.COMPLETED, WorkflowState.COMPLETED_WITH_ERRORS, WorkflowState.FAILED, WorkflowState.CANCELLED},
    WorkflowState.PAUSED: {WorkflowState.RUNNING, WorkflowState.CANCELLED},
    WorkflowState.RECOVERING: {WorkflowState.RUNNING, WorkflowState.FAILED, WorkflowState.CANCELLED},
    WorkflowState.COMPLETED: set(),
    WorkflowState.COMPLETED_WITH_ERRORS: set(),
    WorkflowState.FAILED: set(),
    WorkflowState.CANCELLED: set(),
}


def transition(current: WorkflowState, target: WorkflowState) -> WorkflowState:
    if target not in ALLOWED_TRANSITIONS[current]:
        raise ValueError(f"Invalid workflow transition: {current.value} -> {target.value}")
    return target
