"""Dry-run execution planning."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def build_execution_plan(
    workflow_id: str,
    experiment_id: str,
    workflow_type: str,
    candidate_ids: Iterable[str],
    condition_ids: Iterable[str],
    criteria: Iterable[str],
    model_ids: Iterable[str],
    repeat_count: int = 1,
) -> dict[str, Any]:
    candidate_ids = list(candidate_ids)
    condition_ids = list(condition_ids)
    criteria = list(criteria)
    model_ids = list(model_ids)
    if repeat_count < 1:
        raise ValueError("repeat_count must be at least 1")

    execution_ids: list[str] = []
    for candidate_id in candidate_ids:
        for condition_id in condition_ids:
            for model_id in model_ids:
                for repeat_index in range(1, repeat_count + 1):
                    execution_ids.append(
                        f"{experiment_id}-{candidate_id}-{condition_id}-{model_id.replace('/', '-')}-R{repeat_index:03d}"
                    )

    plan = {
        "workflow_id": workflow_id,
        "experiment_id": experiment_id,
        "workflow_type": workflow_type,
        "candidate_ids": candidate_ids,
        "condition_ids": condition_ids,
        "criteria": criteria,
        "models": model_ids,
        "repeat_count": repeat_count,
        "execution_ids": execution_ids,
        "expected_execution_count": len(execution_ids),
        "estimated_provider_calls": len(execution_ids),
        "dependencies": [],
        "expected_output_artifacts": [
            "raw_response_records",
            "normalized_model_outputs",
            "provenance_manifest",
            "validation_report",
        ],
        "required_authorization": "EXPLICIT_RESEARCH_APPROVAL",
    }
    plan["plan_sha256"] = canonical_sha256(plan)
    return plan
