"""Tests for the Round 1 research dashboard data layer and exports."""

from __future__ import annotations

import json
from pathlib import Path

from dashboard.app import (
    export_comparisons_csv,
    export_executions_jsonl,
    export_metrics_json,
    export_summary_json,
    load_experiment_state,
    render_html,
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
