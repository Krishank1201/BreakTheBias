"""Registry of supported workflow types."""
from __future__ import annotations


WORKFLOW_TYPES = {
    "PM_EVALUATION": "existing PM individual/tournament runner",
    "STRESS_TESTING": "controlled baseline-versus-perturbation suite",
    "CROSS_MODEL_COMPARISON": "paired standardized model comparison",
    "REPEAT_RUN": "repeat execution plan",
    "COMBINED_RESEARCH": "planned sequence across supported components",
}


def validate_workflow_type(workflow_type: str) -> None:
    if workflow_type not in WORKFLOW_TYPES:
        raise ValueError(f"Unsupported workflow type: {workflow_type}")
