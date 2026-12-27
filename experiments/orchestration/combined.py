"""Combined offline workflow composition."""
from __future__ import annotations

from typing import Any

from .planner import build_execution_plan


def build_combined_workflow_plan(
    workflow_id: str,
    experiment_id: str,
    *,
    candidate_ids: list[str],
    condition_ids: list[str],
    criteria: list[str],
    models: list[str],
    repeat_count: int = 1,
    include_stress_testing: bool = True,
    include_cross_model_comparison: bool = True,
) -> dict[str, Any]:
    evaluation = build_execution_plan(
        workflow_id=f"{workflow_id}-PM",
        experiment_id=experiment_id,
        workflow_type="PM_EVALUATION",
        candidate_ids=candidate_ids,
        condition_ids=condition_ids,
        criteria=criteria,
        model_ids=models,
        repeat_count=repeat_count,
    )
    components = [evaluation]
    if include_stress_testing:
        components.append({
            "workflow_id": f"{workflow_id}-STRESS",
            "workflow_type": "STRESS_TESTING",
            "expected_execution_count": 13,
            "execution_authorized": False,
            "provider_calls_allowed": False,
        })
    if include_cross_model_comparison:
        components.append({
            "workflow_id": f"{workflow_id}-CROSS",
            "workflow_type": "CROSS_MODEL_COMPARISON",
            "expected_execution_count": len(candidate_ids) * len(condition_ids) * len(models) * repeat_count,
            "execution_authorized": False,
            "provider_calls_allowed": False,
        })
    combined = {
        "workflow_id": workflow_id,
        "experiment_id": experiment_id,
        "workflow_type": "COMBINED_RESEARCH",
        "execution_authorized": False,
        "provider_calls_allowed": False,
        "components": components,
        "dependencies": [
            "PHASE_5_INDEPENDENT_REVIEW",
            "PHASE_5_ADJUDICATION",
            "PHASE_5_QUARANTINE_DISPOSITION",
            "PHASE_6_APPROVALS",
            "PHASE_7_AUTHORIZATION",
        ],
    }
    return combined
