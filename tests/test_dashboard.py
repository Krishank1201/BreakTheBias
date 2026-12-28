"""Tests for the Round 1 research dashboard data layer and exports."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from http.server import HTTPServer

import pytest

from dashboard.app import (
    _script_json,
    _legacy_dashboard_handler,
    _research_dashboard_handler,
    export_comparisons_csv,
    export_executions_jsonl,
    export_metrics_json,
    export_summary_json,
    filter_research_dashboard_state,
    load_research_dashboard_state,
    load_experiment_state,
    render_html,
    render_research_dashboard_html,
    serve_dashboard,
    serve_research_dashboard,
)
from experiments.baseline_runner import MockGeminiProvider, run_round_01

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "experiments" / "gpt_oss_20b_round_01" / "manifest.json"


@contextmanager
def _serve(handler):
    server = HTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _get_result(url):
    try:
        with urllib.request.urlopen(url) as response:
            return response.status, response.headers, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, json.loads(exc.read())


def test_script_json_escapes_html_script_boundaries():
    payload = {"value": "</script><script>alert(1)</script>&"}
    serialized = _script_json(payload)
    assert "</script>" not in serialized.lower()
    assert json.loads(serialized) == payload


def test_dashboard_empty_directory(tmp_path):
    snap = load_experiment_state(tmp_path)
    assert snap["overview"]["data_mode"] == "empty"
    assert snap["overview"]["total_manifest"] == 0
    assert snap["metrics"]["psr"]["value"] is None


def test_dashboard_with_50_record_mocked_run(tmp_path, monkeypatch):
    monkeypatch.setattr("experiments.live_execution.require_phase7_execution_authorized", lambda: None)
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
    assert state["provenance"]["executions_with_raw_response"] >= 1
    assert all(
        row["verification_status"] != "VERIFIED"
        for row in state["provenance"]["records"]
    )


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
    assert "Recorded evaluation output" in html_text
    assert "HASH_PRESENT_NOT_VERIFIED" in html_text


def test_stress_test_dashboard_is_not_executed():
    suite_path = REPO_ROOT / "experiments/stress_testing/stress_test_suite.json"
    assert suite_path.is_file()
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    assert suite["execution_authorized"] is False
    assert len(suite["test_definitions"]) == 13
    assert all(test["status"] == "NOT_EXECUTED" for test in suite["test_definitions"])


def test_dashboard_api_errors_are_structured_and_unknown_routes_are_404(tmp_path):
    with _serve(_research_dashboard_handler(tmp_path)) as base_url:
        status, headers, payload = _get_result(f"{base_url}/api/research")
        assert status == 200
        assert headers["Cache-Control"] == "no-store"
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert "Python" not in headers["Server"]
        assert payload["overview"]["phase7_status"] == "UNAUTHORIZED"

        status, _, payload = _get_result(f"{base_url}/api/not-a-route")
        assert status == 404
        assert payload["error"]["code"] == "API_ROUTE_NOT_FOUND"

        status, _, payload = _get_result(f"{base_url}/not-a-route")
        assert status == 404
        assert payload["error"]["code"] == "ROUTE_NOT_FOUND"

        malformed_config = tmp_path / "experiments" / "pm_phase7" / "config.proposed.v1.json"
        malformed_config.parent.mkdir(parents=True)
        malformed_config.write_text("{invalid", encoding="utf-8")
        status, _, payload = _get_result(f"{base_url}/api/research")
        assert status == 500
        assert payload["error"]["code"] == "RESEARCH_DATA_INVALID"
        assert str(tmp_path) not in json.dumps(payload)
        assert "JSONDecodeError" not in json.dumps(payload)


def test_research_api_valid_filters_and_rejects_invalid_or_oversized_inputs():
    with _serve(_research_dashboard_handler(REPO_ROOT)) as base_url:
        query = urllib.parse.urlencode({
            "candidate": "PM01",
            "condition": "C01",
            "search": "BTB-PM-R01-PM01-C01",
        })
        status, _, payload = _get_result(f"{base_url}/api/filter?{query}")
        assert status == 200
        assert all(row["candidate_id"] == "PM01" for row in payload["human_records"])
        assert all(row["condition_id"] == "C01" for row in payload["human_records"])

        invalid_requests = [
            ("candidate=NOT_A_CANDIDATE", "INVALID_FILTER_VALUE", 400),
            ("search=" + ("x" * 201), "FILTER_VALUE_TOO_LONG", 400),
            ("unknown=value", "INVALID_QUERY_PARAMETER", 400),
            ("candidate=PM01&candidate=PM02", "DUPLICATE_QUERY_PARAMETER", 400),
            ("candidate=%ZZ", "INVALID_QUERY", 400),
            ("x=" + ("x" * 4200), "REQUEST_TOO_LARGE", 414),
        ]
        for query, code, expected_status in invalid_requests:
            status, _, payload = _get_result(f"{base_url}/api/filter?{query}")
            assert status == expected_status
            assert payload["error"]["code"] == code


def test_malformed_jsonl_and_missing_research_files_are_handled_safely(tmp_path):
    before = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    with _serve(_research_dashboard_handler(tmp_path)) as base_url:
        status, _, empty_payload = _get_result(f"{base_url}/api/research")
        assert status == 200
        assert empty_payload["overview"]["planned_executions"] == 0
        assert empty_payload["source_availability"]["executions"] is False
        assert empty_payload["source_availability"]["readiness"] is False
        after_get = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
        assert after_get == before

        executions = tmp_path / "experiments" / "pm_round_01" / "batch_01" / "executions.jsonl"
        executions.parent.mkdir(parents=True)
        executions.write_text('{"execution_id":\n', encoding="utf-8")
        status, _, payload = _get_result(f"{base_url}/api/research")
        assert status == 500
        assert payload["error"]["code"] == "RESEARCH_DATA_INVALID"
        assert "execution_id" not in json.dumps(payload)


def test_unexpected_api_errors_do_not_leak_exception_details(tmp_path, monkeypatch):
    def fail_with_sensitive_details(_repo_root):
        raise RuntimeError(f"failure at {tmp_path}; api_key=fixture-secret")

    monkeypatch.setattr("dashboard.app.load_research_dashboard_state", fail_with_sensitive_details)
    with _serve(_research_dashboard_handler(tmp_path)) as base_url:
        status, _, payload = _get_result(f"{base_url}/api/research")
        assert status == 500
        assert payload == {
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "The request could not be completed.",
            }
        }
        assert str(tmp_path) not in json.dumps(payload)
        assert "fixture-secret" not in json.dumps(payload)
        assert "RuntimeError" not in json.dumps(payload)


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD", "TRACE", "BREW"])
def test_research_api_rejects_unsupported_methods_without_side_effects(tmp_path, method):
    before = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    with _serve(_research_dashboard_handler(tmp_path)) as base_url:
        request = urllib.request.Request(f"{base_url}/api/research", method=method)
        try:
            urllib.request.urlopen(request)
            raise AssertionError(f"{method} should not be supported")
        except urllib.error.HTTPError as exc:
            assert exc.code == 405
            assert exc.headers["Allow"] == "GET"
            if method == "HEAD":
                assert exc.read() == b""
            else:
                assert json.loads(exc.read())["error"]["code"] == "METHOD_NOT_ALLOWED"
    after = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    assert after == before


def test_legacy_dashboard_routes_are_get_only_and_unknown_paths_are_404(tmp_path):
    with _serve(_legacy_dashboard_handler(tmp_path)) as base_url:
        with urllib.request.urlopen(f"{base_url}/") as response:
            assert response.status == 200
            assert "<html" in response.read().decode("utf-8").lower()

        with urllib.request.urlopen(f"{base_url}/export/summary.json") as response:
            assert response.status == 200
            assert json.loads(response.read())["overview"]["data_mode"] == "empty"

        status, _, payload = _get_result(f"{base_url}/not-a-route")
        assert status == 404
        assert payload["error"]["code"] == "ROUTE_NOT_FOUND"

        request = urllib.request.Request(f"{base_url}/", method="POST")
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(request)
        assert exc_info.value.code == 405
        assert json.loads(exc_info.value.read())["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_research_routes_cannot_start_execution_or_change_authorization(monkeypatch):
    from experiments import live_execution

    calls = []

    def reject_if_called(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("Dashboard routes must not reach live execution.")

    monkeypatch.setattr(live_execution, "authorize_live_execution", reject_if_called)
    auth_path = REPO_ROOT / "experiments" / "pm_phase7" / "config.proposed.v1.json"
    auth_before = auth_path.read_bytes()

    with _serve(_research_dashboard_handler(REPO_ROOT)) as base_url:
        status, _, payload = _get_result(f"{base_url}/api/research")
        assert status == 200
        assert payload["overview"]["phase7_status"] == "UNAUTHORIZED"
        assert payload["orchestration"]["execution_authorized"] is False

        status, _, payload = _get_result(f"{base_url}/api/execute")
        assert status == 404
        assert payload["error"]["code"] == "API_ROUTE_NOT_FOUND"

        request = urllib.request.Request(f"{base_url}/api/execute", method="POST")
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(request)
        assert exc_info.value.code == 405

    assert calls == []
    assert auth_path.read_bytes() == auth_before


def test_research_dashboard_refuses_non_loopback_bind():
    with pytest.raises(ValueError, match="loopback"):
        serve_research_dashboard(REPO_ROOT, host="0.0.0.0")
    with pytest.raises(ValueError, match="loopback"):
        serve_dashboard(REPO_ROOT, host="0.0.0.0")
