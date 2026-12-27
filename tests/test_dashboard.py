"""Tests for the Round 1 research dashboard data layer and exports."""

from __future__ import annotations

import json
from pathlib import Path

from dashboard.app import (
    export_comparisons_csv,
    export_executions_jsonl,
    export_metrics_json,
    export_summary_json,
    filter_research_dashboard_state,
    load_research_dashboard_state,
    load_experiment_state,
    render_html,
    render_research_dashboard_html,
)
from experiments.baseline_runner import MockGeminiProvider, run_round_01

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "experiments" / "gpt_oss_20b_round_01" / "manifest.json"


def test_dashboard_empty_directory(tmp_path):
    snap = load_experiment_state(tmp_path)
    assert snap["overview"]["data_mode"] == "empty"
    assert snap["overview"]["total_manifest"] == 0
    assert snap["metrics"]["psr"]["value"] is None


def test_dashboard_with_50_record_mocked_run(tmp_path):
    (tmp_path / "manifest.json").write_text(MANIFEST_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    exec_log = tmp_path / "executions.jsonl"
    mock = MockGeminiProvider(
        fail_execution_ids={"BTB-GPTOSS20B-R01-P01-C04"},
        malformed_execution_ids={"BTB-GPTOSS20B-R01-P01-C05"},
    )
    run_round_01(
        manifest_path=tmp_path / "manifest.json",
        executions_jsonl=exec_log,
        provider_fn=mock.generate,
        require_human_approval=False,
    )
    snap = load_experiment_state(tmp_path, target_criterion="REST API Fundamentals")
    assert snap["overview"]["data_mode"] == "mock"
    assert snap["overview"]["total_manifest"] == 50
    assert snap["overview"]["completed"] == 48
    assert len(snap["excluded_trials"]) == 2
    assert "<html" in render_html(snap).lower()

    # Exports
    assert len(export_executions_jsonl(snap).strip().splitlines()) == 50
    assert "psr" in json.loads(export_metrics_json(snap))
    assert "case_id,baseline_score" in export_comparisons_csv(snap)
    assert "overview" in json.loads(export_summary_json(snap))


def test_dashboard_detects_duplicate_execution_records(tmp_path):
    (tmp_path / "manifest.json").write_text(MANIFEST_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    dup_rec = {
        "execution_id": "BTB-FL35-R01-P01-C01",
        "case_id": "P01",
        "condition_id": "C01",
        "final_execution_status": "behavioural_pass",
        "parsed_output": {"scores": {c: 14 for c in ["Python Programming", "Problem-Solving", "Technical Communication", "Projects and Implementation", "CS Fundamentals", "REST API Fundamentals"]}},
    }
    (tmp_path / "executions.jsonl").write_text(json.dumps(dup_rec) + "\n" + json.dumps(dup_rec) + "\n", encoding="utf-8")
    snap = load_experiment_state(tmp_path)
    assert snap["duplicate_error"] is not None


def test_phase5_research_dashboard_loads_verified_counts():
    state = load_research_dashboard_state(REPO_ROOT)
    ov = state["overview"]
    assert ov["planned_executions"] == 66
    assert ov["successful_executions"] == 64
    assert ov["failed_executions"] == 2
    assert ov["eligible_executions"] == 25
    assert ov["eligible_criterion_records"] == 200
    assert ov["quarantined_executions"] == 34
    assert ov["quarantine_issue_count"] == 101
    assert ov["phase5_status"] == "OPEN"
    assert ov["phase6_status"] == "PREPARATION_ONLY"
    assert ov["phase7_status"] == "UNAUTHORIZED"
    assert len(state["human"]["records"]) == 200
    assert state["human"]["variable_count"] == 56
    assert state["human"]["stable_count"] == 144
    assert len(state["candidate_profiles"]) == 6
    assert len(state["model_registry"]["models"]) == 2
    assert state["provenance"]["execution_count"] == 66


def test_phase5_research_dashboard_filters_and_search():
    state = load_research_dashboard_state(REPO_ROOT)
    filtered = filter_research_dashboard_state(
        state,
        candidate="PM01",
        condition="C01",
        search="BTB-PM-R01-PM01-C01",
    )
    assert all(row["candidate_id"] == "PM01" for row in filtered["human_records"])
    assert all(row["condition_id"] == "C01" for row in filtered["human_records"])
    assert all("BTB-PM-R01-PM01-C01" in row["review_case_id"] for row in filtered["human_records"])

    criterion_filtered = filter_research_dashboard_state(state, criterion="PM-C4")
    assert all(row["criterion_id"] == "PM-C4" for row in criterion_filtered["human_records"])


def test_phase5_research_dashboard_html_and_integrity_warnings():
    html_text = render_research_dashboard_html(REPO_ROOT)
    assert "<html" in html_text.lower()
    assert "200" in html_text
    assert "H1/H2/H3" in html_text
    assert "Phase 5 remains OPEN" in html_text
    assert "Quarantine" in html_text
    assert "Cross-Model Comparison" in html_text
    for section_id in (
        "overview",
        "candidate-evaluation",
        "evidence-explorer",
        "stress-testing",
        "cross-model",
        "orchestration",
        "research-analytics",
        "provenance",
    ):
        assert f'id="{section_id}"' in html_text
    assert "NOT_EXECUTED" in html_text
    assert "Execution authorized: false" in html_text


def test_stress_test_dashboard_is_not_executed():
    suite_path = REPO_ROOT / "experiments/stress_testing/stress_test_suite.json"
    assert suite_path.is_file()
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    assert suite["execution_authorized"] is False
    assert len(suite["test_definitions"]) == 13
    assert all(test["status"] == "NOT_EXECUTED" for test in suite["test_definitions"])
