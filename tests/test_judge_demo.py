from __future__ import annotations

import json
import re
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from judge_demo import (
    DailyLimitReached, FreeProviderUnavailable, JudgeDemo, Store,
    aggregate_human_scores, handler_for,
)


CRITERIA = [f"PM-C{i}" for i in range(1, 9)]


def fake_runner(matrix_path, output_dir, **kwargs):
    assert kwargs == {"prototype_live": True, "pacing_seconds": 0, "max_retries": 0, "max_tokens": 512}
    evidence = {
        "PM-C1": ["PM01-E2"], "PM-C2": ["PM01-E2"],
        "PM-C3": ["PM01-E2", "PM01-E4"], "PM-C4": ["PM01-E3"],
        "PM-C5": ["PM01-E1"], "PM-C6": ["PM01-E1"],
        "PM-C7": ["PM01-E4"], "PM-C8": ["PM01-E4"],
    }
    assessments = {
        cid: {
            "raw_score": 14 + index % 4,
            "evidence_status": "SUPPORTED",
            "evidence_references": evidence[cid],
            "rationale": f"Synthetic rationale for {cid}",
        }
        for index, cid in enumerate(CRITERIA)
    }
    record = {
        "matrix_id": "FS-0001",
        "execution_id": "FS-0001",
        "status": "success",
        "execution_authorization_mode": "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED",
        "candidate_id": "PM01",
        "condition_id": "C01",
        "provider": "groq",
        "model_id": "openai/gpt-oss-20b",
        "prompt_template_version": "pm_rubric_v1:1.1.0",
        "dataset_sha256": "d" * 64,
        "rubric_sha256": "r" * 64,
        "matrix_sha256": "m" * 64,
        "prompt_sha256": "p" * 64,
        "output_sha256": "o" * 64,
        "git_commit_sha": "test-revision",
        "raw_response": "MUST NEVER BE RETURNED",
        "scored": {
            "assessed_score": 78.125,
            "evidence_coverage": 1.0,
            "recommendation": "HUMAN_REVIEW",
            "recommendation_reason": "Prototype recommendation reason.",
            "parsed": {"criterion_assessments": assessments},
        },
    }
    (output_dir / "executions.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
    return {"total_planned": 1, "processed_now": 1, "skipped_completed": 0, "success": 1, "error": 0}


@pytest.fixture
def running_app(tmp_path):
    app = JudgeDemo(tmp_path / "store", runner=fake_runner, cooldown=0, secret="test-secret")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(app))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        yield app, base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def request(base, path, *, method="GET", data=None, headers=None, opener=None):
    req = urllib.request.Request(base + path, data=data, headers=headers or {}, method=method)
    try:
        response = (opener or urllib.request.build_opener()).open(req, timeout=3)
        return response.status, response.headers, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def get_csrf(base):
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    status, headers, body = request(base, "/", opener=opener)
    assert status == 200
    token = re.search(rb'<meta name="csrf-token" content="([^"]+)"', body).group(1).decode()
    return opener, token


def post_run(base, opener, token, *, data=b"", extra_headers=None):
    headers = {"X-CSRF-Token": token, "Origin": base}
    if extra_headers:
        headers.update(extra_headers)
    return request(base, "/api/run", method="POST", data=data, headers=headers, opener=opener)


def test_candidate_selection_is_fixed_and_evidence_is_displayable(running_app):
    _, base = running_app
    status, _, body = request(base, "/api/candidate")
    candidate = json.loads(body)
    assert status == 200
    assert candidate["candidate_id"] == "PM01"
    assert {item["evidence_id"] for item in candidate["evidence"]} == {
        "PM01-E1", "PM01-E2", "PM01-E3", "PM01-E4"
    }
    assert len(candidate["criteria"]) == 8
    assert request(base, "/api/candidate?candidate=PM02")[0] == 200
    assert json.loads(request(base, "/api/candidate?candidate=PM02")[2])["candidate_id"] == "PM01"


def test_claimed_fixed_workflow_runs_and_saved_result_is_publicly_curated(running_app):
    app, base = running_app
    opener, token = get_csrf(base)
    status, _, body = post_run(base, opener, token)
    payload = json.loads(body)
    assert status == 201
    evaluation_id = payload["evaluation_id"]
    result_status, _, result_body = request(base, "/api/results/" + evaluation_id)
    result = json.loads(result_body)
    assert result_status == 200
    assert result["candidate_id"] == "PM01"
    assert result["authorization_mode"] == "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED"
    assert result["provider"] == "groq"
    assert result["model_id"] == "openai/gpt-oss-20b"
    assert len(result["criteria"]) == 8
    assert result["criteria"][0]["evidence_references"] == ["PM01-E2"]
    assert result["provenance"]["execution_record_sha256"]
    assert "raw_response" not in result
    assert b"MUST NEVER BE RETURNED" not in result_body
    assert request(base, "/result/" + evaluation_id)[0] == 200
    assert (app.root / "runs" / evaluation_id / "executions.jsonl").exists()


def test_saved_result_survives_application_restart(tmp_path):
    root = tmp_path / "persist"
    app = JudgeDemo(root, runner=fake_runner, cooldown=0, secret="secret")
    result = app.run()
    restarted = JudgeDemo(root, runner=fake_runner, cooldown=0, secret="secret")
    assert restarted.store.get(result["evaluation_id"]) == result


def test_duplicate_evaluation_ids_are_rejected(tmp_path):
    store = Store(tmp_path / "duplicate")
    store.save("a" * 32, "now", {"value": 1})
    with pytest.raises(Exception):
        store.save("a" * 32, "later", {"value": 2})
    assert store.get("a" * 32) == {"value": 1}


def test_stale_run_reservation_recovers_after_process_restart(tmp_path):
    store = Store(tmp_path / "stale")
    store.reserve(now=1000, cooldown=60)
    with pytest.raises(Exception):
        store.reserve(now=1100, cooldown=60)
    store.reserve(now=2801, cooldown=60)
    store.finish()


def test_missing_csrf_and_cross_origin_requests_are_rejected_before_runner(running_app):
    app, base = running_app
    calls = []
    app.service.runner = lambda *args, **kwargs: calls.append((args, kwargs))
    assert request(base, "/api/run", method="POST", data=b"", headers={"Origin": base})[0] == 403
    opener, token = get_csrf(base)
    assert post_run(base, opener, token, extra_headers={"Origin": "https://attacker.example"})[0] == 403
    assert calls == []


def test_malformed_or_parameterized_execution_requests_are_rejected(running_app):
    app, base = running_app
    calls = []
    app.service.runner = lambda *args, **kwargs: calls.append((args, kwargs))
    opener, token = get_csrf(base)
    assert post_run(base, opener, token, data=b'{"candidate_id":"PM02"}')[0] == 400
    assert post_run(base, opener, token, data=b"x" * 1025)[0] == 413
    assert request(base, "/api/run?provider=other", method="GET")[0] == 404
    assert request(base, "/api/run?candidate_id=PM02", method="POST", data=b"", headers={"X-CSRF-Token": token}, opener=opener)[0] == 404
    assert request(base, "/api/run", method="POST", data=b"", headers={"X-CSRF-Token": token, "Transfer-Encoding": "chunked"}, opener=opener)[0] == 400
    assert request(base, "/api/candidate/PM02")[0] == 404
    assert calls == []


def test_cooldown_prevents_repeated_execution(running_app):
    app, base = running_app
    app.cooldown = 3600
    opener, token = get_csrf(base)
    assert post_run(base, opener, token)[0] == 201
    status, headers, _ = post_run(base, opener, token)
    assert status == 429
    assert int(headers["Retry-After"]) > 0


def test_unknown_results_are_not_exposed_and_internal_logs_have_no_route(running_app):
    _, base = running_app
    assert request(base, "/api/results/" + "f" * 32)[0] == 404
    assert request(base, "/results/audit/live_execution_attempts.jsonl")[0] == 404
    assert request(base, "/api/results/not-an-id")[0] == 404


def test_runner_failure_returns_generic_error_and_does_not_leak_details(tmp_path):
    def failing(*args, **kwargs):
        raise RuntimeError("secret path C:/private and gsk_sensitive")
    app = JudgeDemo(tmp_path / "fail", runner=failing, cooldown=0, secret="secret")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(app))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        opener, token = get_csrf(base)
        status, _, body = post_run(base, opener, token)
        assert status == 502
        assert b"gsk_sensitive" not in body
        assert b"C:/private" not in body
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_free_provider_failure_is_generic_and_has_no_paid_fallback(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "must-not-be-used")
    calls = []
    def exhausted_runner(*args, **kwargs):
        calls.append(kwargs.copy())
        return {"total_planned": 1, "processed_now": 1, "skipped_completed": 0, "success": 0, "error": 1}
    app = JudgeDemo(tmp_path / "exhausted", runner=exhausted_runner, cooldown=0, secret="secret")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(app))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        opener, token = get_csrf(base)
        status, _, body = post_run(base, opener, token)
        assert status == 503
        assert b"GEMINI_API_KEY" not in body
        assert b"DEMO_REPLAY" in body
        assert len(calls) == 1
        assert calls[0]["max_retries"] == 0
        assert "provider" not in calls[0] and "model" not in calls[0]
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=2)


def test_free_only_daily_limit_stops_before_a_fourth_runner_request(tmp_path):
    calls = []
    def counted_runner(*args, **kwargs):
        calls.append(kwargs.copy())
        return fake_runner(*args, **kwargs)
    app = JudgeDemo(tmp_path / "daily", runner=counted_runner, cooldown=0, daily_limit=2, secret="secret")
    app.run()
    app.run()
    with pytest.raises(DailyLimitReached):
        app.run()
    assert len(calls) == 2
    assert all(call["max_retries"] == 0 for call in calls)


def test_free_only_daily_limit_resets_at_utc_day_boundary(tmp_path):
    store = Store(tmp_path / "day-boundary")
    store.reserve(now=1_800_000_000, cooldown=0, daily_limit=1)
    store.finish()
    with pytest.raises(DailyLimitReached):
        store.reserve(now=1_800_000_001, cooldown=0, daily_limit=1)
    store.reserve(now=1_800_086_400, cooldown=0, daily_limit=1)
    store.finish()


def test_free_only_output_token_cap_is_passed_to_runner(tmp_path):
    seen = []
    def captured_runner(*args, **kwargs):
        seen.append(kwargs.copy())
        return fake_runner(*args, **kwargs)
    app = JudgeDemo(tmp_path / "token-cap", runner=captured_runner, cooldown=0, output_token_cap=128)
    # The normal fixture enforces the deployed default; this wrapper confirms the configured cap
    # reaches the runner while substituting a matching fake assertion.
    def configured_runner(matrix, output, **kwargs):
        assert kwargs == {"prototype_live": True, "pacing_seconds": 0, "max_retries": 0, "max_tokens": 128}
        seen.append(kwargs.copy())
        return fake_runner(matrix, output, **{**kwargs, "max_tokens": 512})
    app.service.runner = configured_runner
    app.run()
    assert seen[0]["max_tokens"] == 128


def test_free_only_rejects_caps_above_hard_ceiling_and_other_modes(tmp_path):
    with pytest.raises(ValueError):
        JudgeDemo(tmp_path / "too-many", runner=fake_runner, daily_limit=11)
    with pytest.raises(ValueError):
        JudgeDemo(tmp_path / "too-many-tokens", runner=fake_runner, output_token_cap=513)
    with pytest.raises(ValueError):
        JudgeDemo(tmp_path / "paid-mode", runner=fake_runner, mode="PAID")


def test_missing_server_key_fails_closed_without_invoking_real_runner(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    app = JudgeDemo(tmp_path / "no-key", cooldown=0)
    with pytest.raises(FreeProviderUnavailable):
        app.run()


def test_demo_replay_returns_existing_fs0001_without_runner_or_storage(running_app):
    app, base = running_app
    status, _, body = request(base, "/api/demo-replay")
    replay = json.loads(body)
    assert status == 200
    assert replay["display_mode"] == "DEMO_REPLAY"
    assert replay["evaluation_id"] == "DEMO-REPLAY-FS-0001"
    assert replay["candidate_id"] == "PM01" and replay["condition_id"] == "C01"
    assert replay["provider"] == "groq" and replay["model_id"] == "openai/gpt-oss-20b"
    assert replay["provenance"]["matrix_id"] == "FS-0001"
    assert len(replay["criteria"]) == 8
    assert app.store.get(replay["evaluation_id"]) is None
    assert "raw_response" not in replay


def test_bundled_fs0001_replay_is_curated_and_integrity_checked(tmp_path, running_app):
    root = Path(__file__).resolve().parents[1]
    replay_path = root / "results/prototype_pilot_02/fs0001_demo_replay.json"
    payload = json.loads(replay_path.read_text(encoding="utf-8"))
    assert "raw_response" not in payload

    app, base = running_app
    replay = app.service.demo_replay()
    assert replay["display_mode"] == "DEMO_REPLAY"
    assert replay["provenance"]["matrix_id"] == "FS-0001"
    assert re.fullmatch(r"[0-9a-f]{64}", replay["provenance"]["execution_record_sha256"])
    assert len(replay["criteria"]) == 8
    assert "raw_response" not in replay
    status, _, comparison_body = request(base, "/api/human-comparison/DEMO-REPLAY-FS-0001")
    comparison = json.loads(comparison_body)
    assert status == 200
    assert comparison["human_records_are_reviews_of_ai_run"] is False
    assert len(comparison["criteria"]) == 8
    assert any(item["comparable"] for item in comparison["criteria"])

    tampered_path = tmp_path / "tampered-replay.json"
    payload["recommendation_reason"] = "modified fixture"
    tampered_path.write_text(json.dumps(payload), encoding="utf-8")
    tampered = JudgeDemo(tmp_path / "tampered-store", runner=fake_runner, cooldown=0,
                         replay_path=tampered_path)
    with pytest.raises(FileNotFoundError):
        tampered.service.demo_replay()


def test_missing_demo_replay_fails_closed_without_generating_replacement(tmp_path):
    app = JudgeDemo(tmp_path / "missing-replay", runner=fake_runner, cooldown=0, replay_path=tmp_path / "absent.jsonl")
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(app))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        status, _, body = request(base, "/api/demo-replay")
        assert status == 503
        assert "no replacement assessment was created" in json.loads(body)["error"]
    finally:
        server.shutdown(); server.server_close(); thread.join(timeout=2)


def test_security_headers_and_fixed_candidate_page(running_app):
    _, base = running_app
    status, headers, body = request(base, "/")
    assert status == 200
    assert headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert b"not a validated hiring decision" in body
    assert request(base, "/static/app.js")[0] == 200


def test_existing_phase6_human_assessments_are_served_as_separate_benchmark(running_app):
    _, base = running_app
    status, _, body = request(base, "/api/human-benchmark")
    benchmark = json.loads(body)
    assert status == 200
    assert benchmark["prototype_only"] is True
    assert benchmark["not_reviews_of_ai_run"] is True
    assert benchmark["reviewer_assessment_count"] == 96
    assert benchmark["adjudication_count"] == 33
    assert set(benchmark["reviewer_attributions"]) == {"INDHU_S_01", "reviewer_02"}
    assert benchmark["adjudicator_attribution"] == "INDHU_ADJ_01"
    r1_c2 = next(row for row in benchmark["assessments"] if row["candidate_id"] == "PM01" and row["criterion_id"] == "PM-C2" and row["review_pass"] == "Reviewer 1")
    assert r1_c2["score"] == 13
    assert r1_c2["evidence_references"] == ["PM01-E2"]
    assert "rationale" in r1_c2 and r1_c2["rationale"]
    pm01 = next(item for item in benchmark["aggregates"] if item["candidate_id"] == "PM01")
    assert pm01["coverage_count"] == 7
    assert pm01["coverage_total"] == 8
    assert pm01["overall_score"] == pytest.approx(109 / 7)
    assert pm01["status"] == "SCORED"


def test_comparison_is_enabled_only_for_exact_candidate_criterion_evidence_match(running_app):
    app, base = running_app
    result = app.run()
    status, _, body = request(base, "/api/human-comparison/" + result["evaluation_id"])
    comparison = json.loads(body)
    assert status == 200
    assert comparison["human_records_are_reviews_of_ai_run"] is False
    rows = {row["criterion_id"]: row for row in comparison["criteria"]}
    assert {cid for cid, row in rows.items() if row["comparable"]} == {
        "PM-C2", "PM-C4", "PM-C5", "PM-C6", "PM-C7", "PM-C8"
    }
    assert rows["PM-C1"]["comparable"] is False
    assert rows["PM-C3"]["comparable"] is False
    assert rows["PM-C2"]["reviewers"][0]["score"] == 13
    assert rows["PM-C2"]["reviewers"][1]["score"] == 18
    assert rows["PM-C2"]["combined_human_score"] == 15.5
    assert rows["PM-C2"]["adjudication"]["score"] == 16
    assert rows["PM-C2"]["adjudication"]["adjudicator_id"] == "INDHU_ADJ_01"


def test_other_candidates_remain_separate_in_human_benchmark(running_app):
    _, base = running_app
    benchmark = json.loads(request(base, "/api/human-benchmark")[2])
    pm02 = [row for row in benchmark["assessments"] if row["candidate_id"] == "PM02"]
    assert len(pm02) == 16
    assert {row["review_pass"] for row in pm02} == {"Reviewer 1", "Reviewer 2"}
    assert request(base, "/api/human-comparison/" + "f" * 32)[0] == 404


def _human_rows(candidate, score_pairs):
    rows = []
    for index, (first, second) in enumerate(score_pairs, 1):
        cid = f"PM-C{index}"
        rows.extend([
            {"candidate_id": candidate, "criterion_id": cid, "review_pass": "Reviewer 1", "score": first},
            {"candidate_id": candidate, "criterion_id": cid, "review_pass": "Reviewer 2", "score": second},
        ])
    return rows


def test_combined_criterion_score_averages_reviewers_and_excludes_null():
    rows = _human_rows("PM01", [(None, 12), (10, 14), (8, 12), (16, 18), (20, 18), (12, 14), (None, None), (None, None)])
    summary = aggregate_human_scores(rows, CRITERIA)[0]
    assert summary["criterion_scores"][0]["combined_score"] == 12
    assert summary["criterion_scores"][0]["reviewer_1_score"] is None
    assert summary["coverage_count"] == 6
    assert summary["overall_score"] == pytest.approx((12 + 12 + 10 + 17 + 19 + 13) / 6)
    assert summary["status"] == "SCORED"


def test_human_aggregation_requires_six_numeric_criteria_and_does_not_rank_below_it():
    enough = aggregate_human_scores(_human_rows("PM01", [(10, 12)] * 6 + [(None, None)] * 2), CRITERIA)[0]
    insufficient = aggregate_human_scores(_human_rows("PM01", [(10, 12)] * 5 + [(None, None)] * 3), CRITERIA)[0]
    assert enough["coverage_count"] == 6
    assert enough["overall_score"] == 11
    assert enough["rank"] == 1
    assert insufficient["coverage_count"] == 5
    assert insufficient["status"] == "INSUFFICIENT_COVERAGE"
    assert insufficient["overall_score"] is None
    assert insufficient["rank"] is None


def test_equal_human_overall_scores_receive_equal_ranks_without_tiebreaker():
    rows = _human_rows("PM01", [(10, 12)] * 6 + [(None, None)] * 2)
    rows += _human_rows("PM02", [(11, 11)] * 6 + [(None, None)] * 2)
    rows += _human_rows("PM03", [(8, 8)] * 6 + [(None, None)] * 2)
    summaries = {item["candidate_id"]: item for item in aggregate_human_scores(rows, CRITERIA)}
    assert summaries["PM01"]["overall_score"] == summaries["PM02"]["overall_score"]
    assert summaries["PM01"]["rank"] == summaries["PM02"]["rank"] == 1
    assert summaries["PM03"]["rank"] == 3


def test_adjudication_is_not_added_as_a_third_reviewer_or_substituted_in_aggregate(running_app):
    app, _ = running_app
    benchmark = app.service.human_benchmark()
    pm01 = next(item for item in benchmark["aggregates"] if item["candidate_id"] == "PM01")
    pmc2 = next(item for item in pm01["criterion_scores"] if item["criterion_id"] == "PM-C2")
    adjudication = next(item for item in benchmark["adjudications"] if item["candidate_id"] == "PM01" and item["criterion_id"] == "PM-C2")
    assert pmc2["reviewer_1_score"] == 13
    assert pmc2["reviewer_2_score"] == 18
    assert pmc2["combined_score"] == 15.5
    assert adjudication["score"] == 16
    assert adjudication["adjudicator_id"] == "INDHU_ADJ_01"
    assert pmc2["combined_score"] != adjudication["score"]
