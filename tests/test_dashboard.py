"""Tests for the Round 1 research dashboard data layer and exports."""

from __future__ import annotations

import http.client
import io
import json
import threading
import urllib.parse
from contextlib import contextmanager
from http.server import HTTPServer
from pathlib import Path
from types import SimpleNamespace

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


class _InMemorySocket:
    """Minimal in-memory socket adapter for BaseHTTPRequestHandler."""

    def __init__(self, raw_request: bytes) -> None:
        self._rfile = io.BytesIO(raw_request)
        self._wfile = io.BytesIO()

    def makefile(self, mode: str, *args, **kwargs):
        if "r" in mode:
            return self._rfile
        return self._wfile

    def sendall(self, data: bytes) -> None:
        self._wfile.write(data)

    def close(self) -> None:
        pass

    @property
    def raw_response(self) -> bytes:
        return self._wfile.getvalue()


class _FakeHTTPResponseSocket:
    """Socket wrapper for http.client.HTTPResponse parsing."""

    def __init__(self, raw_bytes: bytes) -> None:
        self._buf = io.BytesIO(raw_bytes)

    def makefile(self, mode: str, *args, **kwargs):
        return self._buf


def _dispatch(
    handler_cls,
    method: str,
    target: str,
    *,
    headers: dict[str, str] | None = None,
    body: bytes | str | None = None,
) -> tuple[int, http.client.HTTPMessage, bytes]:
    request_headers = {"Host": "127.0.0.1", "Connection": "close", **(headers or {})}
    if body is not None and not any(key.lower() == "content-length" for key in request_headers):
        body_bytes = body.encode("utf-8") if isinstance(body, str) else body
        request_headers["Content-Length"] = str(len(body_bytes))
    else:
        body_bytes = b"" if body is None else (body.encode("utf-8") if isinstance(body, str) else body)
    header_text = "".join(f"{name}: {value}\r\n" for name, value in request_headers.items())
    raw_req = f"{method} {target} HTTP/1.1\r\n{header_text}\r\n".encode("ascii") + body_bytes
    sock = _InMemorySocket(raw_req)
    server = SimpleNamespace(server_name="127.0.0.1", server_port=8501)
    handler_cls(sock, ("127.0.0.1", 0), server)
    resp = http.client.HTTPResponse(_FakeHTTPResponseSocket(sock.raw_response), method=method)
    resp.begin()
    body = resp.read()
    return resp.status, resp.headers, body


def _get_result(handler_cls, path: str):
    if isinstance(handler_cls, HTTPServer):
        return _dashboard_http_request(handler_cls, "GET", path)
    status, headers, body = _dispatch(handler_cls, "GET", path)
    return status, headers, json.loads(body)


@contextmanager
def _running_local_dashboard(repo_root: Path):
    server = HTTPServer(("127.0.0.1", 0), _research_dashboard_handler(repo_root))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _dashboard_http_request(server: HTTPServer, method: str, target: str, payload: dict | None = None):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {} if body is None else {"Content-Type": "application/json"}
    connection.request(method, target, body=body, headers=headers)
    response = connection.getresponse()
    response_body = response.read()
    connection.close()
    return response.status, response.headers, json.loads(response_body)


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
    handler = _research_dashboard_handler(tmp_path)
    status, headers, payload = _get_result(handler, "/api/research")
    assert status == 200
    assert headers["Cache-Control"] == "no-store"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert "Python" not in headers["Server"]
    assert payload["overview"]["phase7_status"] == "UNAUTHORIZED"

    status, _, payload = _get_result(handler, "/api/not-a-route")
    assert status == 404
    assert payload["error"]["code"] == "API_ROUTE_NOT_FOUND"

    status, _, payload = _get_result(handler, "/not-a-route")
    assert status == 404
    assert payload["error"]["code"] == "ROUTE_NOT_FOUND"

    malformed_config = tmp_path / "experiments" / "pm_phase7" / "config.proposed.v1.json"
    malformed_config.parent.mkdir(parents=True)
    malformed_config.write_text("{invalid", encoding="utf-8")
    status, _, payload = _get_result(handler, "/api/research")
    assert status == 500
    assert payload["error"]["code"] == "RESEARCH_DATA_INVALID"
    assert str(tmp_path) not in json.dumps(payload)
    assert "JSONDecodeError" not in json.dumps(payload)


def test_research_api_valid_filters_and_rejects_invalid_or_oversized_inputs():
    handler = _research_dashboard_handler(REPO_ROOT)
    query = urllib.parse.urlencode({
        "candidate": "PM01",
        "condition": "C01",
        "search": "BTB-PM-R01-PM01-C01",
    })
    status, _, payload = _get_result(handler, f"/api/filter?{query}")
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
        status, _, payload = _get_result(handler, f"/api/filter?{query}")
        assert status == expected_status
        assert payload["error"]["code"] == code


def test_malformed_jsonl_and_missing_research_files_are_handled_safely(tmp_path):
    before = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    handler = _research_dashboard_handler(tmp_path)
    status, _, empty_payload = _get_result(handler, "/api/research")
    assert status == 200
    assert empty_payload["overview"]["planned_executions"] == 0
    assert empty_payload["source_availability"]["executions"] is False
    assert empty_payload["source_availability"]["readiness"] is False
    after_get = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    assert after_get == before

    executions = tmp_path / "experiments" / "pm_round_01" / "batch_01" / "executions.jsonl"
    executions.parent.mkdir(parents=True)
    executions.write_text('{"execution_id":\n', encoding="utf-8")
    status, _, payload = _get_result(handler, "/api/research")
    assert status == 500
    assert payload["error"]["code"] == "RESEARCH_DATA_INVALID"
    assert "execution_id" not in json.dumps(payload)


def test_unexpected_api_errors_do_not_leak_exception_details(tmp_path, monkeypatch):
    def fail_with_sensitive_details(_repo_root):
        raise RuntimeError(f"failure at {tmp_path}; api_key=fixture-secret")

    monkeypatch.setattr("dashboard.app.load_research_dashboard_state", fail_with_sensitive_details)
    handler = _research_dashboard_handler(tmp_path)
    status, _, payload = _get_result(handler, "/api/research")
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
    handler = _research_dashboard_handler(tmp_path)
    status, headers, body = _dispatch(handler, method, "/api/research")
    assert status == 405
    assert headers["Allow"] == "GET"
    if method == "HEAD":
        assert body == b""
    else:
        assert json.loads(body)["error"]["code"] == "METHOD_NOT_ALLOWED"
    after = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    assert after == before


def test_legacy_dashboard_routes_are_get_only_and_unknown_paths_are_404(tmp_path):
    handler = _legacy_dashboard_handler(tmp_path)
    status, _, body = _dispatch(handler, "GET", "/")
    assert status == 200
    assert "<html" in body.decode("utf-8").lower()

    status, _, payload = _get_result(handler, "/export/summary.json")
    assert status == 200
    assert payload["overview"]["data_mode"] == "empty"

    status, _, payload = _get_result(handler, "/not-a-route")
    assert status == 404
    assert payload["error"]["code"] == "ROUTE_NOT_FOUND"

    status, _, body = _dispatch(handler, "POST", "/")
    assert status == 405
    assert json.loads(body)["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_research_routes_cannot_start_execution_or_change_authorization(monkeypatch):
    from experiments import live_execution

    calls = []

    def reject_if_called(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("Dashboard routes must not reach live execution.")

    monkeypatch.setattr(live_execution, "authorize_live_execution", reject_if_called)
    auth_path = REPO_ROOT / "experiments" / "pm_phase7" / "config.proposed.v1.json"
    auth_before = auth_path.read_bytes()

    handler = _research_dashboard_handler(REPO_ROOT)
    status, _, payload = _get_result(handler, "/api/research")
    assert status == 200
    assert payload["overview"]["phase7_status"] == "UNAUTHORIZED"
    assert payload["orchestration"]["execution_authorized"] is False

    status, _, payload = _get_result(handler, "/api/execute")
    assert status == 404
    assert payload["error"]["code"] == "API_ROUTE_NOT_FOUND"

    status, _, _ = _dispatch(handler, "POST", "/api/execute")
    assert status == 405

    assert calls == []
    assert auth_path.read_bytes() == auth_before


def _evaluation_post(handler, path: str, payload: dict, *, headers: dict[str, str] | None = None):
    if isinstance(handler, HTTPServer):
        return _dashboard_http_request(handler, "POST", path, payload)
    request_headers = {"Content-Type": "application/json", **(headers or {})}
    status, response_headers, body = _dispatch(handler, "POST", path, headers=request_headers, body=json.dumps(payload))
    return status, response_headers, json.loads(body)


def _valid_claim(candidate_id: str = "PM01", evidence_id: str = "PM01-E1", criterion_id: str = "PM-C1") -> dict:
    return {
        "criterion_id": criterion_id,
        "claim_text": "The candidate led a synthetic onboarding improvement.",
        "evidence_ids": [evidence_id],
        "polarity": "POSITIVE",
        "attribution_claim": "SOLE",
        "transformation_lineage": "ORIGINAL",
    }


def _evaluation_submission(*, claims: list[dict] | None = None, first_status: str = "SUPPORTED", first_score: int | None = 16):
    score_rows = []
    rationales = {}
    for index in range(1, 9):
        criterion_id = f"PM-C{index}"
        if index == 1:
            status = first_status
            score = first_score
            refs = ["PM01-E1"] if status in {"SUPPORTED", "PARTIALLY_SUPPORTED"} else []
            review = status not in {"SUPPORTED", "PARTIALLY_SUPPORTED"}
        else:
            status, score, refs, review = "INSUFFICIENT_EVIDENCE", None, [], True
        score_rows.append({
            "criterion_id": criterion_id,
            "raw_score": score,
            "evidence_status": status,
            "accepted_evidence_ids": refs,
            "requires_human_review": review,
        })
        rationales[criterion_id] = f"Evaluator rationale for {criterion_id}."
    return {
        "candidate_id": "PM01",
        "claims": [_valid_claim()] if claims is None else claims,
        "criterion_scores": score_rows,
        "criterion_rationales": rationales,
    }


def _full_evaluation_submission(candidate_id: str, score_value: int) -> dict:
    dataset = json.loads((REPO_ROOT / "data/candidates/pm_master_profiles_v1.json").read_text(encoding="utf-8"))
    profile = next(item for item in dataset["profiles"] if item["candidate_id"] == candidate_id)
    evidence = profile["evidence"]
    claims = []
    scores = []
    rationales = {}
    for criterion_index in range(1, 9):
        criterion_id = f"PM-C{criterion_index}"
        item = next(record for record in evidence if criterion_id in record["relevant_criteria"])
        evidence_id = item["evidence_id"]
        claims.append({
            "criterion_id": criterion_id,
            "claim_text": f"Synthetic workflow test claim for {criterion_id}.",
            "evidence_ids": [evidence_id],
            "polarity": "POSITIVE",
            "attribution_claim": "SOLE",
            "transformation_lineage": "ORIGINAL",
        })
        scores.append({
            "criterion_id": criterion_id,
            "raw_score": score_value,
            "evidence_status": "SUPPORTED",
            "accepted_evidence_ids": [evidence_id],
            "requires_human_review": False,
        })
        rationales[criterion_id] = f"Evaluator rationale for {criterion_id}, based on the cited synthetic evidence."
    return {
        "candidate_id": candidate_id,
        "claims": claims,
        "criterion_scores": scores,
        "criterion_rationales": rationales,
    }


def _insufficient_evaluation_submission(candidate_id: str) -> dict:
    return {
        "candidate_id": candidate_id,
        "claims": [],
        "criterion_scores": [
            {
                "criterion_id": f"PM-C{index}",
                "raw_score": None,
                "evidence_status": "INSUFFICIENT_EVIDENCE",
                "accepted_evidence_ids": [],
                "requires_human_review": True,
            }
            for index in range(1, 9)
        ],
        "criterion_rationales": {
            f"PM-C{index}": f"Evaluator abstained for PM-C{index} because no claim cited evidence."
            for index in range(1, 9)
        },
    }


def _copy_evaluation_inputs(repo_root: Path) -> None:
    profile_path = repo_root / "data/candidates/pm_master_profiles_v1.json"
    rubric_path = repo_root / "configs/pm_rubric_v1.json"
    profile_path.parent.mkdir(parents=True)
    rubric_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_bytes((REPO_ROOT / "data/candidates/pm_master_profiles_v1.json").read_bytes())
    rubric_path.write_bytes((REPO_ROOT / "configs/pm_rubric_v1.json").read_bytes())


def test_offline_evaluation_catalog_and_candidate_local_evidence_routes():
    handler = _research_dashboard_handler(REPO_ROOT)
    status, _, catalog = _get_result(handler, "/api/evaluation/catalog")
    assert status == 200
    assert len(catalog["candidate_ids"]) == 6
    assert catalog["execution_authorized"] is False
    assert catalog["records_persisted"] is False
    assert len(catalog["criteria"]) == 8
    assert {item["id"] for item in catalog["criteria"]} == {f"PM-C{i}" for i in range(1, 9)}

    status, _, evidence = _get_result(handler, "/api/evaluation/evidence?candidate_id=PM01")
    assert status == 200
    assert evidence["candidate_id"] == "PM01"
    assert {item["evidence_id"] for item in evidence["evidence"]} == {"PM01-E1", "PM01-E2", "PM01-E3", "PM01-E4"}
    assert all(item["evidence_id"].startswith("PM01-") for item in evidence["evidence"])
    status, _, error = _get_result(handler, "/api/evaluation/evidence?candidate_id=PM99")
    assert status == 404
    assert error["error"]["code"] == "UNKNOWN_CANDIDATE"


def test_offline_evaluation_interface_is_rendered_and_labels_scores_as_human_entered():
    page = render_research_dashboard_html(REPO_ROOT)
    assert 'id="offline-evaluator"' in page
    assert "Offline human evaluation" in page
    assert "Criterion scores are entered by the evaluator" in page
    assert "Claim text does not produce a score." in page
    assert "Generate auditable evaluation result" in page
    assert "/api/evaluation/validate-claims" in page
    assert "/api/evaluation/submit" in page
    assert "/api/evaluation/save" in page
    assert 'id="eval-step-sufficiency"' in page
    assert 'id="saved-evaluations"' in page


def test_research_dashboard_orange_black_shell_and_tokens():
    """Verify the modernised Orange & Black UI shell preserves real navigation and design tokens."""
    page = render_research_dashboard_html(REPO_ROOT)
    for token in (
        "--bg-main:#0B0B0D",
        "--bg-secondary:#121214",
        "--bg-elevated:#1A1A1D",
        "--border:#29292E",
        "--orange:#FF6B00",
        "--orange-bright:#FF8533",
        "--text-main:#F5F5F5",
        "--text-secondary:#A1A1AA",
        "--text-muted:#71717A",
        "--success:#22C55E",
        "--warning:#F59E0B",
        "--error:#EF4444",
    ):
        assert token in page, f"Missing design token: {token}"
    for shell_marker in (
        'id="sidebar"',
        'id="sidebar-toggle"',
        'id="topbar-section-title"',
        "Overview",
        "Candidates",
        "Evaluations",
        "Evidence Review",
        "Comparisons",
        "Research Insights",
        "System / Governance",
        "Audit Logs",
        "Phase 5: OPEN",
        "OFFLINE · READ-ONLY",
        "@media(max-width:960px)",
        "@media(max-width:640px)",
    ):
        assert shell_marker in page, f"Missing UI shell marker: {shell_marker}"


def test_research_dashboard_accessibility_and_duplicate_submit_guards():
    """Verify 44x44 touch targets, focus-visible, aria-live, Escape handling, and submit guards."""
    page = render_research_dashboard_html(REPO_ROOT)
    assert "width:44px;height:44px" in page
    assert "min-height:44px" in page
    assert ":focus-visible" in page
    assert 'aria-expanded="false"' in page
    assert 'aria-live="polite"' in page
    assert "ev.key==='Escape'" in page
    assert "if(btn.disabled)return;btn.disabled=true" in page
    assert "btn.textContent='Evaluating...'" in page
    assert "btn.textContent='Saving...'" in page


def test_offline_evaluation_claim_submission_validates_and_rejects_bad_references():
    handler = _research_dashboard_handler(REPO_ROOT)
    status, _, result = _evaluation_post(handler, "/api/evaluation/validate-claims", {
        "candidate_id": "PM01", "claims": [_valid_claim()],
    })
    assert status == 200
    assert result["status"] == "CLAIMS_VALIDATED"
    assert result["claim_results"][0]["status"] == "PASS"

    for claim, expected_error in (
        (_valid_claim(evidence_id="PM01-E999"), "UNKNOWN_EVIDENCE:PM01-E999"),
        (_valid_claim(evidence_id="PM02-E1"), "UNKNOWN_EVIDENCE:PM02-E1"),
        (_valid_claim(criterion_id="PM-C99"), "UNSUPPORTED_CRITERION:PM-C99"),
    ):
        status, _, result = _evaluation_post(handler, "/api/evaluation/validate-claims", {
            "candidate_id": "PM01", "claims": [claim],
        })
        assert status == 422
        assert result["status"] == "VALIDATION_FAILED"
        assert any(expected_error in error for error in result["errors"])


def test_offline_evaluation_shows_ambiguity_abstention_and_auditable_result():
    handler = _research_dashboard_handler(REPO_ROOT)
    ambiguous = _valid_claim()
    ambiguous["attribution_claim"] = "TEAM"
    status, _, claim_result = _evaluation_post(handler, "/api/evaluation/validate-claims", {
        "candidate_id": "PM01", "claims": [ambiguous],
    })
    assert status == 200
    assert claim_result["claim_results"][0]["status"] == "AMBIGUOUS_ATTRIBUTION"
    assert claim_result["requires_human_review"] is True

    contradictory = _full_evaluation_submission("PM01", 16)
    contradictory["claims"].append({
        **contradictory["claims"][0],
        "claim_text": "Opposing interpretation of the same synthetic evidence.",
        "polarity": "NEGATIVE",
    })
    contradictory["criterion_scores"][0].update({
        "raw_score": None,
        "evidence_status": "CONTRADICTED",
        "accepted_evidence_ids": ["PM01-E1"],
        "requires_human_review": True,
    })
    status, _, contradiction_validation = _evaluation_post(handler, "/api/evaluation/validate-claims", {
        "candidate_id": "PM01", "claims": contradictory["claims"],
    })
    assert status == 200
    assert contradiction_validation["contradictions"]["PM-C1"] == ["PM01-E1"]
    status, _, contradiction_result = _evaluation_post(handler, "/api/evaluation/submit", contradictory)
    assert status == 200
    assert contradiction_result["criterion_results"][0]["evidence_status"] == "CONTRADICTED"
    assert contradiction_result["overall_recommendation"]["recommendation"] == "HUMAN_REVIEW"

    payload = _evaluation_submission(claims=[], first_status="INSUFFICIENT_EVIDENCE", first_score=None)
    status, _, result = _evaluation_post(handler, "/api/evaluation/submit", payload)
    assert status == 200
    assert result["status"] == "COMPLETED_OFFLINE"
    assert result["execution_authorized"] is False
    assert result["criterion_results"][0]["evidence_status"] == "INSUFFICIENT_EVIDENCE"
    assert result["criterion_results"][0]["raw_score"] is None
    assert result["overall_recommendation"]["recommendation"] == "INSUFFICIENT_EVIDENCE"
    assert result["audit_records"]
    assert all(record["integrity_verified"] is True for record in result["audit_records"])
    assert any(record["entry"]["validation_outcome"] == "EVALUATOR_RATIONALE" for record in result["audit_records"])


def test_offline_evaluation_rejects_invalid_score_and_malformed_submission():
    handler = _research_dashboard_handler(REPO_ROOT)
    invalid_score = _evaluation_submission()
    invalid_score["criterion_scores"][0]["raw_score"] = 20.5
    status, _, result = _evaluation_post(handler, "/api/evaluation/submit", invalid_score)
    assert status == 422
    assert result["status"] == "VALIDATION_FAILED"
    assert any("INVALID_RAW_SCORE:PM-C1" in error for error in result["errors"])

    missing_rationale = _evaluation_submission()
    del missing_rationale["criterion_rationales"]["PM-C8"]
    status, _, error = _evaluation_post(handler, "/api/evaluation/submit", missing_rationale)
    assert status == 400
    assert error["error"]["code"] == "INVALID_EVALUATION_INPUT"

    status, _, error = _dispatch(
        handler, "POST", "/api/evaluation/validate-claims",
        headers={"Content-Type": "application/json"}, body="{bad json",
    )
    assert status == 400
    assert json.loads(error)["error"]["code"] == "MALFORMED_JSON"


def test_offline_evaluation_post_security_and_existing_get_only_protections():
    handler = _research_dashboard_handler(REPO_ROOT)
    payload = json.dumps({"candidate_id": "PM01", "claims": [_valid_claim()]})
    status, _, error = _dispatch(
        handler, "POST", "/api/evaluation/validate-claims",
        headers={"Content-Type": "application/json", "Host": "attacker.example"}, body=payload,
    )
    assert status == 403
    assert json.loads(error)["error"]["code"] == "LOCAL_REQUEST_REQUIRED"

    status, _, error = _dispatch(
        handler, "POST", "/api/evaluation/validate-claims",
        headers={"Content-Type": "application/json", "Origin": "http://attacker.example"}, body=payload,
    )
    assert status == 403
    assert json.loads(error)["error"]["code"] == "CROSS_ORIGIN_REQUEST_REJECTED"

    status, _, error = _dispatch(
        handler, "POST", "/api/evaluation/validate-claims", headers={"Content-Type": "text/plain"}, body=payload,
    )
    assert status == 415
    assert json.loads(error)["error"]["code"] == "JSON_REQUIRED"

    status, _, error = _dispatch(
        handler, "POST", "/api/evaluation/validate-claims", headers={"Content-Type": "application/json"},
    )
    assert status == 411
    assert json.loads(error)["error"]["code"] == "CONTENT_LENGTH_REQUIRED"

    status, _, error = _dispatch(
        handler, "POST", "/api/evaluation/validate-claims",
        headers={"Content-Type": "application/json", "Content-Length": "65537"}, body=b"",
    )
    assert status == 413
    assert json.loads(error)["error"]["code"] == "REQUEST_TOO_LARGE"

    status, headers, error = _dispatch(handler, "POST", "/api/research", body="{}")
    assert status == 405
    assert headers["Allow"] == "GET"
    assert json.loads(error)["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_offline_evaluation_is_read_only_and_does_not_call_network(monkeypatch):
    import socket
    import urllib.request

    def no_network(*_args, **_kwargs):
        raise AssertionError("Offline evaluation must not access the network.")

    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    auth_path = REPO_ROOT / "experiments/pm_phase7/config.proposed.v1.json"
    audit_path = REPO_ROOT / "results/audit/live_execution_attempts.jsonl"
    before = {path: path.read_bytes() for path in (auth_path, audit_path) if path.is_file()}
    handler = _research_dashboard_handler(REPO_ROOT)
    status, _, result = _evaluation_post(handler, "/api/evaluation/submit", _evaluation_submission())
    assert status == 200
    assert result["execution_authorized"] is False
    assert {path: path.read_bytes() for path in before} == before


def test_complete_offline_evaluation_workflow_upload_validate_score_save_and_compare(tmp_path):
    _copy_evaluation_inputs(tmp_path)
    profiles_path = tmp_path / "data/candidates/pm_master_profiles_v1.json"
    rubric_path = tmp_path / "configs/pm_rubric_v1.json"
    original_inputs = (profiles_path.read_bytes(), rubric_path.read_bytes())
    handler = _research_dashboard_handler(tmp_path)
    dataset = json.loads(profiles_path.read_text(encoding="utf-8"))
    pm01 = next(item for item in dataset["profiles"] if item["candidate_id"] == "PM01")

    status, _, extracted = _get_result(handler, "/api/evaluation/candidate?candidate_id=PM01")
    assert status == 200
    assert extracted["source"]["dataset_id"] == "pm_master_profiles_v1"
    assert extracted["extraction_status"] == "EXTRACTED_FROM_SYNTHETIC_BENCHMARK"
    assert {item["evidence_id"] for item in extracted["evidence"]} == {item["evidence_id"] for item in pm01["evidence"]}

    status, _, uploaded = _evaluation_post(handler, "/api/evaluation/candidate", {"candidate_profile": pm01})
    assert status == 200
    assert uploaded["candidate"]["candidate_id"] == "PM01"
    modified_profile = json.loads(json.dumps(pm01))
    modified_profile["evidence"][0]["description"] += " invented change"
    status, _, upload_error = _evaluation_post(handler, "/api/evaluation/candidate", {"candidate_profile": modified_profile})
    assert status == 422
    assert upload_error["error"]["code"] == "CANDIDATE_SOURCE_MISMATCH"

    pm01_payload = _full_evaluation_submission("PM01", 16)
    status, _, claims_validation = _evaluation_post(handler, "/api/evaluation/validate-claims", {
        "candidate_id": "PM01", "claims": pm01_payload["claims"],
    })
    assert status == 200
    assert claims_validation["status"] == "CLAIMS_VALIDATED"
    assert all(item["status"] == "PASS" for item in claims_validation["claim_results"])

    status, _, calculated = _evaluation_post(handler, "/api/evaluation/submit", pm01_payload)
    assert status == 200
    assert calculated["status"] == "COMPLETED_OFFLINE"
    assert len(calculated["criterion_results"]) == 8
    assert calculated["overall_recommendation"]["recommendation"] == "ADVANCE"
    assert calculated["execution_authorized"] is False

    evaluation_id = "67f6e49d-2840-4df1-8e96-c5503c53a6df"
    status, _, saved_pm01 = _evaluation_post(handler, "/api/evaluation/save", {
        **pm01_payload,
        "evaluation_id": evaluation_id,
    })
    assert status == 201
    assert saved_pm01["evaluation_id"] == evaluation_id
    assert saved_pm01["candidate_id"] == "PM01"
    assert saved_pm01["store_integrity_sha256"]
    assert saved_pm01["execution_authorized"] is False
    assert len(saved_pm01["criterion_scores"]) == 8
    assert saved_pm01["criterion_rationales"]["PM-C1"]
    assert saved_pm01["evidence_references"]
    assert all(item["integrity_verified"] for item in saved_pm01["audit_records"])

    status, _, duplicate = _evaluation_post(handler, "/api/evaluation/save", {
        **pm01_payload,
        "evaluation_id": evaluation_id,
    })
    assert status == 409
    assert duplicate["error"]["code"] == "DUPLICATE_EVALUATION"

    pm02_payload = _full_evaluation_submission("PM02", 14)
    status, _, saved_pm02 = _evaluation_post(handler, "/api/evaluation/save", {
        **pm02_payload,
        "evaluation_id": "d110b92c-7ef6-48c2-827f-c9171ac68211",
    })
    assert status == 201
    assert saved_pm02["overall_recommendation"]["recommendation"] == "HUMAN_REVIEW"

    pm03_insufficient = _insufficient_evaluation_submission("PM03")
    status, _, abstention_result = _evaluation_post(handler, "/api/evaluation/submit", pm03_insufficient)
    assert status == 200
    assert abstention_result["overall_recommendation"]["recommendation"] == "INSUFFICIENT_EVIDENCE"
    assert abstention_result["overall_recommendation"]["weighted_score_100"] is None
    assert abstention_result["execution_authorized"] is False
    assert all(item["raw_score"] is None for item in abstention_result["criterion_results"])
    status, _, saved_pm03 = _evaluation_post(handler, "/api/evaluation/save", {
        **pm03_insufficient,
        "evaluation_id": "590228a8-4184-4ce7-9b71-302230670fc6",
    })
    assert status == 201
    assert saved_pm03["abstained"] is True
    assert saved_pm03["evidence_sufficient"] is False
    assert saved_pm03["human_review_required"] is True

    restarted_handler = _research_dashboard_handler(tmp_path)
    status, _, saved = _get_result(restarted_handler, "/api/evaluation/saved")
    assert status == 200
    assert saved["execution_authorized"] is False
    assert len(saved["evaluations"]) == 3
    assert any(item["candidate_id"] == "PM03" and item["abstained"] for item in saved["evaluations"])
    status, _, comparison = _get_result(
        restarted_handler,
        "/api/evaluation/compare?candidate_a=PM01&candidate_b=PM02",
    )
    assert status == 200
    assert [item["candidate_id"] for item in comparison["candidates"]] == ["PM01", "PM02"]
    assert comparison["candidates"][0]["overall_recommendation"]["recommendation"] == "ADVANCE"
    assert comparison["candidates"][1]["overall_recommendation"]["recommendation"] == "HUMAN_REVIEW"

    store_files = list((tmp_path / "data/local_evaluations").glob("*.json"))
    assert len(store_files) == 3
    assert set(path.parent.name for path in store_files) == {"local_evaluations"}
    assert (profiles_path.read_bytes(), rubric_path.read_bytes()) == original_inputs


def test_local_evaluation_store_detects_tampering_and_unsafe_paths(tmp_path):
    from experiments.local_evaluation_store import EvaluationStoreError, LocalEvaluationStore

    _copy_evaluation_inputs(tmp_path)
    handler = _research_dashboard_handler(tmp_path)
    payload = _full_evaluation_submission("PM01", 16)
    evaluation_id = "9ced79eb-04c3-40f0-8e0c-226c91f12ce8"
    status, _, saved = _evaluation_post(handler, "/api/evaluation/save", {**payload, "evaluation_id": evaluation_id})
    assert status == 201
    record_path = tmp_path / "data/local_evaluations" / f"{evaluation_id}.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["criterion_rationales"]["PM-C1"] = "tampered"
    record_path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(EvaluationStoreError, match="integrity"):
        LocalEvaluationStore(tmp_path).list_records()


def test_saved_evaluations_load_after_actual_dashboard_server_restart(tmp_path, monkeypatch):
    import socket
    import urllib.request

    from experiments import live_execution

    _copy_evaluation_inputs(tmp_path)
    actual_create_connection = socket.create_connection

    def allow_loopback_only(address, *args, **kwargs):
        if address[0] not in {"127.0.0.1", "localhost", "::1"}:
            raise AssertionError("Dashboard workflow attempted an external network connection.")
        return actual_create_connection(address, *args, **kwargs)

    def reject_provider_request(*_args, **_kwargs):
        raise AssertionError("Dashboard workflow must not call providers or execution authorization.")

    monkeypatch.setattr(socket, "create_connection", allow_loopback_only)
    monkeypatch.setattr(urllib.request, "urlopen", reject_provider_request)
    monkeypatch.setattr(live_execution, "authorize_live_execution", reject_provider_request)
    monkeypatch.setattr(live_execution, "require_phase7_execution_authorized", reject_provider_request)

    payloads = (
        (_full_evaluation_submission("PM01", 16), "2e39f4c2-8df9-4729-b8d2-985b53147389"),
        (_full_evaluation_submission("PM02", 14), "c30e6af3-a964-46f4-988d-8996f655ed11"),
    )
    with _running_local_dashboard(tmp_path) as first_dashboard:
        for payload, evaluation_id in payloads:
            status, _, result = _evaluation_post(first_dashboard, "/api/evaluation/save", {
                **payload,
                "evaluation_id": evaluation_id,
            })
            assert status == 201
            assert result["execution_authorized"] is False
        status, _, first_load = _get_result(first_dashboard, "/api/evaluation/saved")
        assert status == 200
        assert len(first_load["evaluations"]) == 2

    with _running_local_dashboard(tmp_path) as restarted_dashboard:
        status, _, after_restart = _get_result(restarted_dashboard, "/api/evaluation/saved")
        assert status == 200
        assert {item["evaluation_id"] for item in after_restart["evaluations"]} == {item[1] for item in payloads}
        status, _, comparison = _get_result(
            restarted_dashboard,
            "/api/evaluation/compare?candidate_a=PM01&candidate_b=PM02",
        )
        assert status == 200
        assert [item["candidate_id"] for item in comparison["candidates"]] == ["PM01", "PM02"]
        assert after_restart["execution_authorized"] is False


def test_research_dashboard_refuses_non_loopback_bind():
    with pytest.raises(ValueError, match="loopback"):
        serve_research_dashboard(REPO_ROOT, host="0.0.0.0")
    with pytest.raises(ValueError, match="loopback"):
        serve_dashboard(REPO_ROOT, host="0.0.0.0")
