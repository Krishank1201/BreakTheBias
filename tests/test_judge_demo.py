from __future__ import annotations

import builtins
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

@pytest.fixture
def running_app(tmp_path):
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
    monkeypatch.setenv("BTB_OPERATING_MODE", "OFFLINE_ONLY")
    monkeypatch.setenv("BTB_OFFLINE_DAILY_REQUEST_LIMIT", "3")
    monkeypatch.setenv("BTB_JUDGE_COOLDOWN_SECONDS", "60")
    monkeypatch.setenv("PORT", "43127")
    observed = {}
    monkeypatch.setattr(judge_demo, "serve", lambda app, host, port, secure: observed.update(
        app=app, host=host, port=port, secure=secure))
    judge_demo.main()
    assert observed["host"] == "0.0.0.0"
    assert observed["port"] == 43127
    assert observed["app"].mode == "OFFLINE_ONLY"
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
    assert b"Run synthetic assessment" in body and b"GROQ_API_KEY" not in body
    mode = json.loads(request(base, "/api/mode")[2])
    assert mode["mode"] == "OFFLINE_ONLY" and mode["provider_calls_enabled"] is False
    assert mode["phase7_authorized"] is False
    assert json.loads(request(base, "/healthz")[2])["phase7_authorized"] is False
    static = request(base, "/static/app.js")[2]
    assert b"deterministic offline rubric assessment" in static
    assert b"Groq key is not configured" not in static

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
