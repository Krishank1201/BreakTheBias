from __future__ import annotations

import builtins
import hashlib
import json
import os
import re
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import judge_demo
from judge_demo import DailyLimitReached, JudgeDemo, RateLimited, Store, aggregate_human_scores, handler_for

CRITERIA = [f"PM-C{i}" for i in range(1, 9)]

@pytest.fixture(autouse=True)
def prevent_unmocked_provider_calls(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

@pytest.fixture
def running_app(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = JudgeDemo(tmp_path / "store", cooldown=0, secret="test-secret")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(app))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        yield app, base
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=2)

def request(base, path, *, method="GET", data=None, headers=None, opener=None):
    req = urllib.request.Request(base + path, data=data, headers=headers or {}, method=method)
    try:
        response = (opener or urllib.request.build_opener()).open(req, timeout=3)
        return response.status, response.headers, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()

def get_csrf(base):
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    status, _, body = request(base, "/", opener=opener)
    assert status == 200
    token = re.search(rb'<meta name="csrf-token" content="([^"]+)"', body).group(1).decode()
    return opener, token

def post_run(base, opener, token, *, data=b"", extra_headers=None):
    headers = {"X-CSRF-Token": token, "Origin": base}
    if extra_headers: headers.update(extra_headers)
    return request(base, "/api/run", method="POST", data=data, headers=headers, opener=opener)

def test_candidate_selection_is_fixed_and_evidence_is_displayable(running_app):
    _, base = running_app
    status, _, body = request(base, "/api/candidate")
    candidate = json.loads(body)
    assert status == 200 and candidate["candidate_id"] == "PM01"
    assert {item["evidence_id"] for item in candidate["evidence"]} == {"PM01-E1", "PM01-E2", "PM01-E3", "PM01-E4"}
    assert len(candidate["criteria"]) == 8
    assert json.loads(request(base, "/api/candidate?candidate=PM02")[2])["candidate_id"] == "PM01"

def test_offline_assessment_runs_eight_criteria_and_saves_retrievable_result(running_app):
    app, base = running_app
    opener, token = get_csrf(base)
    status, _, body = post_run(base, opener, token)
    payload = json.loads(body)
    assert status == 201
    result_status, _, result_body = request(base, "/api/results/" + payload["evaluation_id"])
    result = json.loads(result_body)
    assert result_status == 200
    assert result["candidate_id"] == "PM01"
    assert result["assessment_method"] == "OFFLINE_RULE_BASED_PROTOTYPE"
    assert result["provenance"]["execution_mode"] == "OFFLINE_DETERMINISTIC_SYNTHETIC"
    assert result["provenance"]["execution_authorized"] is False
    assert len(result["criteria"]) == 8
    actual = {item["evidence_id"] for item in app.service.candidate["evidence"]}
    for criterion in result["criteria"]:
        assert set(criterion["evidence_references"]) <= actual
        if criterion["score"] is not None:
            assert criterion["accepted_evidence_references"]
            assert criterion["score"] in range(0, 21)
    assert result["criteria"][0]["score"] is None
    assert result["criteria"][0]["evidence_status"] == "INSUFFICIENT_EVIDENCE"
    assert result["recommendation"] != "ADVANCE"
    assert "raw_response" not in result
    assert request(base, "/result/" + payload["evaluation_id"])[0] == 200

def test_repeated_runs_get_distinct_ids_and_are_computed_not_replay(running_app):
    app, _ = running_app
    first = app.run(); second = app.run()
    assert first["evaluation_id"] != second["evaluation_id"]
    assert first["created_at"] != second["created_at"]
    assert first["assessment_method"] == second["assessment_method"] == "OFFLINE_RULE_BASED_PROTOTYPE"
    assert first["criteria"] == second["criteria"]
    assert first["evaluation_id"] != "DEMO-REPLAY-FS-0001"
    assert app.store.get(first["evaluation_id"]) == first
    assert app.store.get(second["evaluation_id"]) == second

def test_saved_result_survives_application_restart(tmp_path):
    root = tmp_path / "persist"
    app = JudgeDemo(root, cooldown=0, secret="secret")
    result = app.run()
    restarted = JudgeDemo(root, cooldown=0, secret="secret")
    assert restarted.store.get(result["evaluation_id"]) == result

def test_duplicate_evaluation_ids_are_rejected(tmp_path):
    store = Store(tmp_path / "duplicate")
    store.save("a" * 32, "now", {"value": 1})
    with pytest.raises(Exception): store.save("a" * 32, "later", {"value": 2})
    assert store.get("a" * 32) == {"value": 1}

def test_stale_run_reservation_recovers_after_process_restart(tmp_path):
    store = Store(tmp_path / "stale")
    store.reserve(now=1000, cooldown=60)
    with pytest.raises(RateLimited): store.reserve(now=1100, cooldown=60)
    store.reserve(now=2801, cooldown=60); store.finish()

def test_missing_csrf_and_cross_origin_requests_are_rejected_before_assessment(running_app):
    _, base = running_app
    assert request(base, "/api/run", method="POST", data=b"", headers={"Origin": base})[0] == 403
    opener, token = get_csrf(base)
    assert post_run(base, opener, token, extra_headers={"Origin": "https://attacker.example"})[0] == 403

def test_malformed_or_parameterized_execution_requests_are_rejected(running_app):
    _, base = running_app
    opener, token = get_csrf(base)
    assert post_run(base, opener, token, data=b'{"candidate_id":"PM02"}')[0] == 400
    assert post_run(base, opener, token, data=b"x" * 1025)[0] == 413
    assert request(base, "/api/run?provider=other", method="GET")[0] == 404
    assert request(base, "/api/run?candidate_id=PM02", method="POST", data=b"", headers={"X-CSRF-Token": token}, opener=opener)[0] == 404
    assert request(base, "/api/run", method="POST", data=b"", headers={"X-CSRF-Token": token, "Transfer-Encoding": "chunked"}, opener=opener)[0] == 400
    assert request(base, "/api/candidate/PM02")[0] == 404

def test_cooldown_prevents_repeated_execution(running_app):
    app, base = running_app; app.cooldown = 3600
    opener, token = get_csrf(base)
    assert post_run(base, opener, token)[0] == 201
    status, headers, _ = post_run(base, opener, token)
    assert status == 429 and int(headers["Retry-After"]) > 0

def test_daily_limit_stops_before_extra_assessment(tmp_path):
    app = JudgeDemo(tmp_path / "daily", cooldown=0, daily_limit=2, secret="secret")
    app.run(); app.run()
    with pytest.raises(DailyLimitReached): app.run()

def test_daily_limit_resets_at_utc_day_boundary(tmp_path):
    store = Store(tmp_path / "day-boundary")
    store.reserve(now=1_800_000_000, cooldown=0, daily_limit=1); store.finish()
    with pytest.raises(DailyLimitReached): store.reserve(now=1_800_000_001, cooldown=0, daily_limit=1)
    store.reserve(now=1_800_086_400, cooldown=0, daily_limit=1); store.finish()

def test_no_groq_credentials_or_provider_imports_are_required(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("BTB_GROQ_FREE_PLAN_CONFIRMED", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    original_import = builtins.__import__
    blocked = []
    def guarded(name, *args, **kwargs):
        if name == "providers" or name.startswith("providers.") or name == "experiments.pm_runner":
            blocked.append(name)
            raise AssertionError("provider/experiment runner import attempted")
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", guarded)
    app = JudgeDemo(tmp_path / "without-key", cooldown=0, secret="secret")
    result = app.run()
    assert result["assessment_method"] == "OFFLINE_RULE_BASED_PROTOTYPE"
    assert blocked == []

def test_offline_mode_rejects_other_modes_and_invalid_daily_limits(tmp_path):
    with pytest.raises(ValueError): JudgeDemo(tmp_path / "bad-mode", mode="PAID")
    with pytest.raises(ValueError): JudgeDemo(tmp_path / "bad-limit", daily_limit=101)

def test_main_binds_render_port_in_offline_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("BTB_JUDGE_DATA_DIR", str(tmp_path / "render-data"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setenv("BTB_OPERATING_MODE", judge_demo.OPERATING_MODE)
    monkeypatch.setenv("BTB_GEMINI_DAILY_REQUEST_LIMIT", "3")
    monkeypatch.setenv("BTB_JUDGE_COOLDOWN_SECONDS", "60")
    monkeypatch.setenv("PORT", "43127")
    observed = {}
    monkeypatch.setattr(judge_demo, "serve", lambda app, host, port, secure: observed.update(
        app=app, host=host, port=port, secure=secure))
    judge_demo.main()
    assert observed["host"] == "0.0.0.0"
    assert observed["port"] == 43127
    assert observed["app"].mode == judge_demo.OPERATING_MODE
    assert observed["app"].service.run()["assessment_method"] == "OFFLINE_RULE_BASED_PROTOTYPE"

def test_demo_replay_returns_genuine_fs0001_without_new_storage(running_app):
    app, base = running_app
    status, _, body = request(base, "/api/demo-replay")
    replay = json.loads(body)
    assert status == 200 and replay["display_mode"] == "DEMO_REPLAY"
    assert replay["evaluation_id"] == "DEMO-REPLAY-FS-0001"
    assert replay["candidate_id"] == "PM01" and replay["condition_id"] == "C01"
    assert replay["provider"] == "groq" and replay["model_id"] == "openai/gpt-oss-20b"
    assert replay["provenance"]["matrix_id"] == "FS-0001" and len(replay["criteria"]) == 8
    assert app.store.get(replay["evaluation_id"]) is None

def test_bundled_fs0001_replay_integrity_and_human_comparison(running_app):
    root = Path(__file__).resolve().parents[1]
    replay_path = root / "results/prototype_pilot_02/fs0001_demo_replay.json"
    original_bytes = replay_path.read_bytes()
    app, base = running_app
    replay = app.service.demo_replay()
    assert replay["display_mode"] == "DEMO_REPLAY"
    assert replay["provenance"]["matrix_id"] == "FS-0001" and len(replay["criteria"]) == 8
    assert replay_path.read_bytes() == original_bytes
    status, _, body = request(base, "/api/human-comparison/DEMO-REPLAY-FS-0001")
    comparison = json.loads(body)
    assert status == 200 and comparison["human_records_are_reviews_of_assessment"] is False
    assert len(comparison["criteria"]) == 8 and any(row["comparable"] for row in comparison["criteria"])

def test_tampered_or_missing_replay_fails_closed(tmp_path):
    replay_path = tmp_path / "tampered.json"
    replay_path.write_text('{"display_mode":"DEMO_REPLAY"}', encoding="utf-8")
    app = JudgeDemo(tmp_path / "tampered-store", cooldown=0, replay_path=replay_path)
    with pytest.raises(FileNotFoundError): app.service.demo_replay()
    missing = JudgeDemo(tmp_path / "missing-store", cooldown=0, replay_path=tmp_path / "absent.json")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(missing))
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        status, _, body = request(base, "/api/demo-replay")
        assert status == 503 and "no replacement assessment was created" in json.loads(body)["error"]
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=2)

def test_assessment_failure_is_generic_and_does_not_leak_details(running_app, monkeypatch):
    app, base = running_app
    monkeypatch.setattr(app.service.engine, "assess", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("gsk_secret C:/private")))
    opener, token = get_csrf(base)
    status, _, body = post_run(base, opener, token)
    assert status == 502 and b"gsk_secret" not in body and b"C:/private" not in body

def test_health_mode_security_headers_and_offline_page(running_app):
    _, base = running_app
    status, headers, body = request(base, "/")
    assert status == 200 and headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert b"Run synthetic assessment" in body and b"GROQ_API_KEY" not in body and b"GEMINI_API_KEY" not in body
    mode = json.loads(request(base, "/api/mode")[2])
    assert mode["mode"] == judge_demo.OPERATING_MODE and mode["provider_calls_enabled"] is False
    assert mode["phase7_authorized"] is False
    assert json.loads(request(base, "/healthz")[2])["phase7_authorized"] is False
    page = request(base, "/")[2]
    assert b"GEMINI_STRUCTURED_PROTOTYPE" in page
    assert b"OFFLINE_RULE_BASED_FALLBACK" in page
    assert b"This needs the BreakTheBias server" not in page
    assert b"Groq key is not configured" not in page

def test_supplied_design_css_is_preserved_and_inline_content_has_csp_nonces(running_app):
    _, base = running_app
    status, headers, body = request(base, "/")
    assert status == 200
    match = re.search(rb'<style nonce="([^"]+)">(.*?)</style>', body, re.S)
    assert match
    nonce, css = match.groups()
    assert hashlib.sha256(css).hexdigest() == "c07b2cf033587ab65769fcf8cde415218517b28e87a7362dcd140015b9496ce8"
    assert body.count(b"<script nonce=\"" + nonce + b"\">") == 2
    csp = headers["Content-Security-Policy"]
    assert f"script-src 'self' 'nonce-{nonce.decode()}'" in csp
    assert f"style-src 'self' 'nonce-{nonce.decode()}'" in csp
    assert "font-src 'self' data:" in csp and "connect-src 'self'" in csp

def test_supplied_design_keeps_all_sections_and_uses_one_candidate_fetch():
    page = (judge_demo.INDEX).read_text(encoding="utf-8")
    assert re.findall(r'<section data-page="([^"]+)"', page) == ["home", "assess", "results", "human", "methodology", "about"]
    assert page.count('/api/candidate') == 1
    assert "candidateLoad=get(\"/api/candidate\")" in page
    assert "async function get(path,options={})" in page

def test_unknown_results_and_internal_logs_are_not_exposed(running_app):
    _, base = running_app
    assert request(base, "/api/results/" + "f" * 32)[0] == 404
    assert request(base, "/results/audit/live_execution_attempts.jsonl")[0] == 404
    assert request(base, "/api/results/not-an-id")[0] == 404

def test_phase6_human_benchmark_and_offline_comparison_remain_available(running_app):
    app, base = running_app
    status, _, body = request(base, "/api/human-benchmark")
    benchmark = json.loads(body)
    assert status == 200 and benchmark["prototype_only"] and benchmark["not_reviews_of_ai_run"]
    assert benchmark["reviewer_assessment_count"] == 96 and benchmark["adjudication_count"] == 33
    assert set(benchmark["reviewer_attributions"]) == {"INDHU_S_01", "reviewer_02"}
    assert benchmark["adjudicator_attribution"] == "INDHU_ADJ_01"
    pm01 = next(row for row in benchmark["aggregates"] if row["candidate_id"] == "PM01")
    assert pm01["coverage_count"] == 7 and pm01["coverage_total"] == 8
    assert pm01["overall_score"] == pytest.approx(109 / 7) and pm01["status"] == "SCORED"
    assessment = app.run()
    status, _, body = request(base, "/api/human-comparison/" + assessment["evaluation_id"])
    comparison = json.loads(body)
    assert status == 200 and comparison["human_records_are_reviews_of_assessment"] is False
    rows = {row["criterion_id"]: row for row in comparison["criteria"]}
    assert len(rows) == 8
    assert {cid for cid, row in rows.items() if row["comparable"]} == {
        "PM-C2", "PM-C3", "PM-C4", "PM-C5", "PM-C6", "PM-C7", "PM-C8"
    }
    assert rows["PM-C2"]["assessment_score"] == 18
    assert [row["score"] for row in rows["PM-C2"]["reviewers"]] == [13, 18]
    assert rows["PM-C2"]["combined_human_score"] == 15.5
    assert rows["PM-C2"]["adjudication"]["score"] == 16
    assert rows["PM-C1"]["comparable"] is False
    assert request(base, "/api/human-comparison/" + "f" * 32)[0] == 404

def _human_rows(candidate, score_pairs):
    rows = []
    for index, (first, second) in enumerate(score_pairs, 1):
        cid = f"PM-C{index}"
        rows.extend([{"candidate_id": candidate, "criterion_id": cid, "review_pass": "Reviewer 1", "score": first},
                     {"candidate_id": candidate, "criterion_id": cid, "review_pass": "Reviewer 2", "score": second}])
    return rows

def test_combined_human_score_averages_reviewers_and_excludes_null():
    rows = _human_rows("PM01", [(None, 12), (10, 14), (8, 12), (16, 18), (20, 18), (12, 14), (None, None), (None, None)])
    summary = aggregate_human_scores(rows, CRITERIA)[0]
    assert summary["criterion_scores"][0]["combined_score"] == 12
    assert summary["coverage_count"] == 6
    assert summary["overall_score"] == pytest.approx((12 + 12 + 10 + 17 + 19 + 13) / 6)

def test_human_aggregation_requires_six_of_eight_and_does_not_rank_below_it():
    enough = aggregate_human_scores(_human_rows("PM01", [(10, 12)] * 6 + [(None, None)] * 2), CRITERIA)[0]
    insufficient = aggregate_human_scores(_human_rows("PM01", [(10, 12)] * 5 + [(None, None)] * 3), CRITERIA)[0]
    assert enough["coverage_count"] == 6 and enough["overall_score"] == 11 and enough["rank"] == 1
    assert insufficient["status"] == "INSUFFICIENT_COVERAGE" and insufficient["overall_score"] is None and insufficient["rank"] is None

def test_human_ties_share_competition_rank():
    rows = _human_rows("PM01", [(10, 12)] * 6 + [(None, None)] * 2)
    rows += _human_rows("PM02", [(11, 11)] * 6 + [(None, None)] * 2)
    rows += _human_rows("PM03", [(8, 8)] * 6 + [(None, None)] * 2)
    summaries = {item["candidate_id"]: item for item in aggregate_human_scores(rows, CRITERIA)}
    assert summaries["PM01"]["overall_score"] == summaries["PM02"]["overall_score"]
    assert summaries["PM01"]["rank"] == summaries["PM02"]["rank"] == 1
    assert summaries["PM03"]["rank"] == 3

def test_adjudication_is_not_an_extra_reviewer_or_substituted_score(running_app):
    app, _ = running_app
    benchmark = app.service.human_benchmark()
    pm01 = next(row for row in benchmark["aggregates"] if row["candidate_id"] == "PM01")
    pmc2 = next(row for row in pm01["criterion_scores"] if row["criterion_id"] == "PM-C2")
    adjudication = next(row for row in benchmark["adjudications"] if row["candidate_id"] == "PM01" and row["criterion_id"] == "PM-C2")
    assert pmc2["reviewer_1_score"] == 13 and pmc2["reviewer_2_score"] == 18
    assert pmc2["combined_score"] == 15.5 and adjudication["score"] == 16
    assert pmc2["combined_score"] != adjudication["score"]

class FakeGemini:
    def __init__(self, *, api_key, default_model, response_text=None, error=None):
        self.api_key = api_key
        self.default_model = default_model
        self.response_text = response_text
        self.error = error
        self.calls = []
    def generate(self, **kwargs):
        from providers.base import ProviderResponse
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return ProviderResponse(
            provider="gemini", model_id=self.default_model, response_text=self.response_text,
            request_id="mock-request-no-secret", usage={"prompt_tokens": 321, "completion_tokens": 122, "total_tokens": 443},
        )

def valid_gemini_response(app, *, insufficient=()):
    evidence = app.service.candidate["evidence"]
    criterion_assessments = {}
    for index, criterion in enumerate(app.service.criteria, 1):
        relevant = next((item for item in evidence if criterion["id"] in item.get("relevant_criteria", [])), None)
        refs = [] if criterion["id"] in insufficient or relevant is None else [relevant["evidence_id"]]
        criterion_assessments[criterion["id"]] = {
            "raw_score": None if not refs else 10 + index,
            "evidence_status": "INSUFFICIENT_EVIDENCE" if not refs else "SUPPORTED",
            "evidence_references": refs,
            "rationale": "The listed candidate evidence is considered against the existing criterion anchors.",
        }
    return json.dumps({
        "criterion_assessments": criterion_assessments,
        "recommendation": "HUMAN_REVIEW",
        "recommendation_reason": "Human review is appropriate for this prototype assessment.",
    })

def fake_gemini_factory(response_text=None, error=None):
    calls = []
    def create(**kwargs):
        provider = FakeGemini(**kwargs, response_text=response_text, error=error)
        calls.append(provider)
        return provider
    return create, calls

def test_gemini_primary_uses_structured_schema_evidence_validation_and_saves(tmp_path):
    app = JudgeDemo(tmp_path / "gemini", cooldown=0, secret="secret", gemini_api_key="server-test-secret")
    factory, providers = fake_gemini_factory(valid_gemini_response(app))
    app.service.gemini_provider_factory = factory
    result = app.run()
    assert result["assessment_method"] == "GEMINI_STRUCTURED_PROTOTYPE"
    assert result["provider"] == "gemini" and result["model_id"] == "gemini-3.8-flash"
    assert result["authorization_mode"] == "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED"
    assert result["provenance"]["execution_authorized"] is False
    assert len(result["criteria"]) == 8
    valid_ids = {item["evidence_id"] for item in app.service.candidate["evidence"]}
    for criterion in result["criteria"]:
        assert set(criterion["evidence_references"]) <= valid_ids
        assert criterion["validation"]["status"] == "PASS"
    assert providers[0].calls[0]["model"] == "gemini-3.8-flash"
    assert providers[0].calls[0]["max_retries"] == 0
    assert providers[0].calls[0]["response_json_schema"]["properties"]["criterion_assessments"]["required"] == CRITERIA
    assert app.store.get(result["evaluation_id"]) == result
    second = app.run()
    assert second["evaluation_id"] != result["evaluation_id"]
    assert second["created_at"] != result["created_at"]
    with app.store.db() as db:
        usage = db.execute("SELECT provider,model,outcome,input_tokens,output_tokens FROM provider_usage").fetchone()
    assert usage == ("gemini", "gemini-3.8-flash", "success", 321, 122)
    assert "server-test-secret" not in json.dumps(result)
    comparison = app.service.human_comparison(result)
    assert comparison["human_records_are_reviews_of_assessment"] is False
    assert len(comparison["criteria"]) == 8

def test_gemini_result_and_human_comparison_http_routes(running_app):
    app, base = running_app
    app.service.gemini_api_key = "fake-key"
    factory, _ = fake_gemini_factory(valid_gemini_response(app))
    app.service.gemini_provider_factory = factory
    opener, token = get_csrf(base)
    status, _, body = post_run(base, opener, token)
    assert status == 201
    evaluation_id = json.loads(body)["evaluation_id"]
    result_status, _, result_body = request(base, "/api/results/" + evaluation_id)
    result = json.loads(result_body)
    assert result_status == 200 and result["assessment_method"] == "GEMINI_STRUCTURED_PROTOTYPE"
    comparison_status, _, comparison_body = request(base, "/api/human-comparison/" + evaluation_id)
    comparison = json.loads(comparison_body)
    assert comparison_status == 200 and len(comparison["criteria"]) == 8
    assert comparison["human_records_are_reviews_of_assessment"] is False

def test_gemini_insufficient_criterion_abstains_and_keeps_eight_records(tmp_path):
    app = JudgeDemo(tmp_path / "gemini-insufficient", cooldown=0, secret="secret", gemini_api_key="fake-key")
    factory, _ = fake_gemini_factory(valid_gemini_response(app, insufficient={"PM-C1", "PM-C2", "PM-C3", "PM-C4"}))
    app.service.gemini_provider_factory = factory
    result = app.run()
    assert len(result["criteria"]) == 8
    assert result["criteria"][0]["score"] is None
    assert result["criteria"][0]["evidence_status"] == "INSUFFICIENT_EVIDENCE"
    assert result["evidence_coverage"] == 0.5
    assert result["recommendation"] == "HUMAN_REVIEW"

def test_gemini_invalid_evidence_output_uses_labelled_offline_fallback(tmp_path):
    app = JudgeDemo(tmp_path / "gemini-invalid", cooldown=0, secret="secret", gemini_api_key="fake-key")
    output = json.loads(valid_gemini_response(app))
    output["criterion_assessments"]["PM-C2"]["evidence_references"] = ["PM99-E1"]
    factory, _ = fake_gemini_factory(json.dumps(output))
    app.service.gemini_provider_factory = factory
    result = app.run()
    assert result["assessment_method"] == "OFFLINE_RULE_BASED_FALLBACK"
    assert result["fallback_reason"] == "invalid_structured_output"
    assert len(result["criteria"]) == 8
    with app.store.db() as db:
        assert db.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 1
        assert db.execute("SELECT error_type FROM provider_usage").fetchone()[0] == "invalid_structured_output"

def test_gemini_duplicate_evidence_reference_is_rejected(tmp_path):
    app = JudgeDemo(tmp_path / "gemini-duplicate-ref", cooldown=0, secret="secret", gemini_api_key="fake-key")
    output = json.loads(valid_gemini_response(app))
    references = output["criterion_assessments"]["PM-C2"]["evidence_references"]
    references.append(references[0])
    factory, _ = fake_gemini_factory(json.dumps(output))
    app.service.gemini_provider_factory = factory
    result = app.run()
    assert result["assessment_method"] == "OFFLINE_RULE_BASED_FALLBACK"
    assert result["fallback_reason"] == "invalid_structured_output"

def test_gemini_auth_and_quota_errors_are_sanitized_and_logged(tmp_path):
    from providers.base import QuotaExhaustedError
    app = JudgeDemo(tmp_path / "gemini-error", cooldown=0, secret="secret", gemini_api_key="secret-credential")
    factory, _ = fake_gemini_factory(error=QuotaExhaustedError("secret-credential leaked in provider message", "gemini", "quota_exhausted"))
    app.service.gemini_provider_factory = factory
    result = app.run()
    assert result["assessment_method"] == "OFFLINE_RULE_BASED_FALLBACK"
    assert result["fallback_reason"] == "quota_exhausted"
    with app.store.db() as db:
        row = db.execute("SELECT outcome,error_type FROM provider_usage").fetchone()
    assert row == ("error", "quota_exhausted")
    assert "secret-credential" not in json.dumps(result)

def test_gemini_http_error_is_clear_and_does_not_disclose_provider_detail(running_app):
    from providers.base import AuthenticationError
    app, base = running_app
    app.service.gemini_api_key = "fake-server-key"
    factory, _ = fake_gemini_factory(error=AuthenticationError("fake-server-key private-detail", "gemini", "authentication_error"))
    app.service.gemini_provider_factory = factory
    opener, token = get_csrf(base)
    status, _, body = post_run(base, opener, token)
    assert status == 201
    evaluation_id = json.loads(body)["evaluation_id"]
    result = json.loads(request(base, "/api/results/" + evaluation_id)[2])
    assert result["assessment_method"] == "OFFLINE_RULE_BASED_FALLBACK"
    assert result["fallback_reason"] == "authentication_error"
    assert b"fake-server-key" not in body and b"private-detail" not in body

def test_gemini_uses_existing_daily_limit_without_retrying_provider(running_app):
    app, _ = running_app
    app.service.gemini_api_key = "fake-key"
    app.daily_limit = 1
    factory, providers = fake_gemini_factory(valid_gemini_response(app))
    app.service.gemini_provider_factory = factory
    app.run()
    with pytest.raises(DailyLimitReached):
        app.run()
    assert len(providers) == 1
    assert providers[0].calls[0]["max_retries"] == 0

def test_offline_fallback_remains_available_when_key_is_absent(tmp_path):
    app = JudgeDemo(tmp_path / "no-gemini", cooldown=0, secret="secret", gemini_api_key="")
    result = app.run()
    assert result["assessment_method"] == "OFFLINE_RULE_BASED_PROTOTYPE"
    assert result["provenance"]["execution_mode"] == "OFFLINE_DETERMINISTIC_SYNTHETIC"

def test_gemini_output_limit_is_bounded(tmp_path):
    with pytest.raises(ValueError):
        JudgeDemo(tmp_path / "too-many-tokens", max_output_tokens=100_000)
