"""Unified workflow orchestrator with fail-closed authorization."""
from __future__ import annotations

from typing import Any

from experiments.phase7_engineering import phase7_readiness
from .checkpoint import create_checkpoint
from .planner import build_execution_plan
from .registry import validate_workflow_type
from .state import WorkflowState, transition


class UnifiedOrchestrator:
    def __init__(self) -> None:
        self.state = WorkflowState.DRAFT

    def plan(
        self,
        *,
        workflow_id: str,
        experiment_id: str,
        workflow_type: str,
        candidate_ids: list[str],
        condition_ids: list[str],
        criteria: list[str],
        models: list[str],
        repeat_count: int = 1,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        validate_workflow_type(workflow_type)
        self.state = transition(self.state, WorkflowState.VALIDATING)
        plan = build_execution_plan(
            workflow_id,
            experiment_id,
            workflow_type,
            candidate_ids,
            condition_ids,
            criteria,
            models,
            repeat_count,
        )
        readiness = phase7_readiness()
        if not readiness["execution_authorized"]:
            self.state = transition(self.state, WorkflowState.BLOCKED)
        elif dry_run:
            self.state = transition(self.state, WorkflowState.READY)
        else:
            raise ValueError("Live execution is prohibited by this offline orchestrator")
        return {
            "plan": plan,
            "state": self.state.value,
            "dry_run": dry_run,
            "provider_calls_allowed": False,
            "authorization": readiness,
            "checkpoint": create_checkpoint(
                workflow_id=workflow_id,
                state=self.state.value,
                execution_ids=plan["execution_ids"],
                pending_ids=set(plan["execution_ids"]) if self.state == WorkflowState.BLOCKED else set(),
                provenance={"plan_sha256": plan["plan_sha256"]},
            ),
        }
