"""Offline workflow validation."""
from __future__ import annotations

from typing import Any

from .registry import validate_workflow_type


def validate_workflow_config(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = [
        "workflow_id",
        "experiment_id",
        "workflow_type",
        "candidate_ids",
        "condition_ids",
        "criteria",
        "models",
        "repeat_count",
    ]
    for field in required:
        if field not in config:
            errors.append(f"missing workflow field: {field}")
    if "workflow_type" in config:
        try:
            validate_workflow_type(config["workflow_type"])
        except ValueError as exc:
            errors.append(str(exc))
    if config.get("repeat_count", 1) < 1:
        errors.append("repeat_count must be at least 1")
    if config.get("execution_authorized") is not False:
        errors.append("execution_authorized must remain false")
    return errors


def validate_execution_plan(plan: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = [
        "workflow_id",
        "experiment_id",
        "workflow_type",
        "candidate_ids",
        "condition_ids",
        "criteria",
        "models",
        "repeat_count",
        "execution_ids",
        "expected_execution_count",
        "estimated_provider_calls",
    ]
    for field in required:
        if field not in plan:
            errors.append(f"missing plan field: {field}")
    execution_ids = plan.get("execution_ids", [])
    if len(execution_ids) != len(set(execution_ids)):
        errors.append("duplicate execution IDs in plan")
    if plan.get("expected_execution_count") != len(execution_ids):
        errors.append("expected_execution_count mismatches execution_ids")
    if plan.get("estimated_provider_calls") != len(execution_ids):
        errors.append("estimated_provider_calls mismatches execution_ids")
    return errors
