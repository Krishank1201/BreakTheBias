import json
from pathlib import Path

import pytest

from experiments.orchestration.state import WorkflowState, transition
from experiments.orchestration.registry import validate_workflow_type
from experiments.orchestration.planner import build_execution_plan
from experiments.orchestration.checkpoint import create_checkpoint, save_checkpoint, load_checkpoint
from experiments.orchestration.recovery import resume_checkpoint
from experiments.orchestration.aggregator import aggregate_results
from experiments.orchestration.validator import validate_workflow_config, validate_execution_plan
from experiments.orchestration.orchestrator import UnifiedOrchestrator
from experiments.orchestration.dashboard import workflow_dashboard_state


def test_workflow_registry_and_lifecycle():
    validate_workflow_type("PM_EVALUATION")
    with pytest.raises(ValueError):
        validate_workflow_type("UNKNOWN")
    assert transition(WorkflowState.DRAFT, WorkflowState.VALIDATING) == WorkflowState.VALIDATING
    assert transition(WorkflowState.VALIDATING, WorkflowState.BLOCKED) == WorkflowState.BLOCKED
    with pytest.raises(ValueError):
        transition(WorkflowState.COMPLETED, WorkflowState.RUNNING)


def test_execution_plan_counts_and_hash():
    plan = build_execution_plan(
        "W1",
        "EXP1",
        "CROSS_MODEL_COMPARISON",
        ["PM01", "PM02"],
        ["C01"],
        ["PM-C1"],
        ["groq/model-a", "gemini/model-b"],
        repeat_count=2,
    )
    assert plan["expected_execution_count"] == 8
    assert plan["estimated_provider_calls"] == 8
    assert len(plan["execution_ids"]) == 8
    assert len(set(plan["execution_ids"])) == 8
    assert validate_execution_plan(plan) == []
    assert len(plan["plan_sha256"]) == 64


def test_workflow_config_validation_and_authorization_block():
    config = {
        "workflow_id": "W1",
        "experiment_id": "EXP1",
        "workflow_type": "PM_EVALUATION",
        "candidate_ids": ["PM01"],
        "condition_ids": ["C01"],
        "criteria": ["PM-C1"],
        "models": ["groq/model-a"],
        "repeat_count": 1,
        "execution_authorized": False,
    }
    assert validate_workflow_config(config) == []
    orchestrator = UnifiedOrchestrator()
    result = orchestrator.plan(
        workflow_id="W1",
        experiment_id="EXP1",
        workflow_type="PM_EVALUATION",
        candidate_ids=["PM01"],
        condition_ids=["C01"],
        criteria=["PM-C1"],
        models=["groq/model-a"],
        repeat_count=1,
        dry_run=True,
    )
    assert result["state"] == "BLOCKED"
    assert result["dry_run"] is True
    assert result["provider_calls_allowed"] is False
    assert result["authorization"]["execution_authorized"] is False


def test_checkpoint_save_resume_and_duplicate_ids(tmp_path):
    checkpoint = create_checkpoint(
        "W1",
        "RUNNING",
        ["E1", "E2", "E3"],
        completed_ids=["E1"],
        failed_ids=["E2"],
        pending_ids=["E3"],
        partial_outputs={"E1": {"status": "success"}},
    )
    path = tmp_path / "checkpoint.json"
    save_checkpoint(path, checkpoint)
    loaded = load_checkpoint(path)
    assert loaded["completed_execution_ids"] == ["E1"]
    assert loaded["failed_execution_ids"] == ["E2"]
    assert loaded["pending_execution_ids"] == ["E3"]
    recovered = resume_checkpoint(loaded, execution_authorized=False)
    assert recovered["state"] == "BLOCKED"
    assert recovered["pending_execution_ids"] == ["E3"]


def test_aggregate_results_and_failed_tasks():
    result = aggregate_results([
        {"execution_id": "E1", "status": "success", "aggregate_score": 80.0, "candidate_id": "PM01", "criterion_scores": {"PM-C1": 16.0}, "recommendation": "ADVANCE"},
        {"execution_id": "E2", "status": "error", "failure_classification": "API_ERROR", "candidate_id": "PM02"},
    ])
    assert result["execution_count"] == 2
    assert result["status_counts"]["success"] == 1
    assert result["status_counts"]["error"] == 1
    assert result["missing_or_failed_executions"] == ["E2"]


def test_dashboard_state_is_read_only():
    plan = build_execution_plan(
        "W1", "EXP1", "PM_EVALUATION", ["PM01"], ["C01"], ["PM-C1"], ["groq/model-a"], 1
    )
    checkpoint = create_checkpoint(
        "W1",
        "BLOCKED",
        plan["execution_ids"],
        pending_ids=plan["execution_ids"],
    )
    state = workflow_dashboard_state("W1", "BLOCKED", plan, checkpoint)
    assert state["execution_authorized"] is False
    assert state["provider_calls_allowed"] is False
    assert state["planned_tasks"] == 1
    assert state["pending_tasks"] == 1


def test_combined_workflow_plan_is_offline_and_blocked():
    from experiments.orchestration.combined import build_combined_workflow_plan

    combined = build_combined_workflow_plan(
        "W-COMBINED",
        "EXP-COMBINED",
        candidate_ids=["PM01", "PM02"],
        condition_ids=["C01"],
        criteria=["PM-C1"],
        models=["groq/model-a"],
        repeat_count=2,
        include_stress_testing=True,
        include_cross_model_comparison=True,
    )
    assert combined["workflow_type"] == "COMBINED_RESEARCH"
    assert combined["execution_authorized"] is False
    assert combined["provider_calls_allowed"] is False
    assert len(combined["components"]) == 3


def test_combined_workflow_duplicate_execution_plan_rejected_by_validator():
    plan = build_execution_plan(
        "W-DUP", "EXP-DUP", "CROSS_MODEL_COMPARISON",
        ["PM01"], ["C01"], ["PM-C1"], ["groq/model-a"], repeat_count=1,
    )
    plan["execution_ids"].append(plan["execution_ids"][0])
    plan["expected_execution_count"] = len(plan["execution_ids"])
    plan["estimated_provider_calls"] = len(plan["execution_ids"])
    errors = validate_execution_plan(plan)
    assert any("duplicate execution IDs" in error for error in errors)
