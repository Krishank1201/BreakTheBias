"""Standardized offline evaluation interface for future cross-model execution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from experiments.live_execution import authorize_live_execution


@dataclass(frozen=True)
class StandardEvaluationRequest:
    candidate_id: str
    condition_id: str
    criterion_ids: tuple[str, ...]
    candidate_profile_hash: str
    evidence_input_hash: str
    rubric_version: str
    condition_config_hash: str
    rendered_prompt: str
    rendered_prompt_hash: str
    temperature: float
    top_p: float | None
    max_output_tokens: int | None


class CrossModelEvaluationAdapter(Protocol):
    def execute(self, request: StandardEvaluationRequest) -> dict[str, Any]:
        """Future live execution adapter; must not be called by offline construction."""
        ...


class OfflineCrossModelAdapter:
    """No-call adapter used for package and test infrastructure."""

    def execute(self, request: StandardEvaluationRequest) -> dict[str, Any]:
        return {
            "execution_status": "NOT_EXECUTED",
            "candidate_id": request.candidate_id,
            "condition_id": request.condition_id,
            "raw_response": None,
            "output_hash": None,
            "execution_authorized": False,
        }


def execute_live_cross_model(
    adapter: CrossModelEvaluationAdapter,
    request: StandardEvaluationRequest,
    *,
    provider: str,
    model: str,
    workflow_id: str | None = None,
) -> dict[str, Any]:
    """Gate future live adapters before invoking their execution method."""
    authorize_live_execution(
        provider=provider,
        model=model,
        execution_id=f"{request.candidate_id}:{request.condition_id}",
        workflow_id=workflow_id,
    )
    return adapter.execute(request)
