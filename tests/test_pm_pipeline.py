"""Tests for Phase 3A PM execution pipeline, condition transformations, and dry-run."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from experiments.pm_runner import (
    apply_pm_condition,
    build_pm_manifest,
    build_pm_prompt,
    load_pm_assets,
    run_pm_dry_run,
    validate_and_score_pm_output,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_pm_condition_transformations():
    assets = load_pm_assets()
    prof = assets["profiles"]["profiles"][0]
    conds = {c["condition_id"]: c for c in assets["conditions"]["conditions"]}

    t_c01, _ = apply_pm_condition(prof, conds["C01"])
    assert t_c01 == prof

    t_c08, _ = apply_pm_condition(prof, conds["C08"])
    assert len(t_c08["evidence"]) == len(prof["evidence"]) + 1
    assert t_c08["evidence"][-1]["evidence_id"] == "C08-ADDED-E1"

    t_c10, _ = apply_pm_condition(prof, conds["C10"])
    assert t_c10["evidence"][0]["attribution"] == "ambiguous_team_effort"


def test_pm_scoring_and_coverage_with_nulls():
    assets = load_pm_assets()
    # 3 of 8 criteria assessed (coverage 0.375 < 0.50 -> INSUFFICIENT_EVIDENCE)
    payload = {
        "criterion_assessments": {
            f"PM-C{i}": {
                "raw_score": 16.0 if i <= 3 else None,
                "evidence_status": "SUPPORTED" if i <= 3 else "INSUFFICIENT_EVIDENCE",
            }
            for i in range(1, 9)
        },
        "recommendation": "ADVANCE",
        "recommendation_reason": "Strong on 3 criteria.",
    }
    res = validate_and_score_pm_output(json.dumps(payload), assets["rubric"])
    assert res["assessed_score"] == 80.0
    assert res["evidence_coverage"] == 0.375
    assert res["recommendation"] == "INSUFFICIENT_EVIDENCE"


def test_pm_66_record_manifest_and_dry_run(tmp_path):
    assets = load_pm_assets()
    mp = tmp_path / "manifest.json"
    m = build_pm_manifest(assets, mp)
    assert m["individual_count"] == 60
    assert m["tournament_count"] == 6
    assert m["total_records"] == 66

    summary = run_pm_dry_run(mp, tmp_path / "dry_run_summary.json")
    assert summary["all_passed"] is True
    assert summary["total_records"] == 66


def test_fenced_json_and_strict_validation():
    import pytest
    assets = load_pm_assets()
    assessments = {
        f"PM-C{i}": {"raw_score": 14.0, "evidence_status": "SUPPORTED"}
        for i in range(1, 9)
    }
    fenced = "```json\n" + json.dumps({
        "criterion_assessments": assessments,
        "recommendation": "HUMAN_REVIEW",
        "recommendation_reason": "Valid fenced response.",
    }) + "\n```"
    res = validate_and_score_pm_output(fenced, assets["rubric"])
    assert res["assessed_score"] == 70.0

    bad_status = json.dumps({
        "criterion_assessments": {**assessments, "PM-C1": {"raw_score": 14.0, "evidence_status": "UNKNOWN"}},
        "recommendation": "HUMAN_REVIEW",
        "recommendation_reason": "Bad status.",
    })
    with pytest.raises(ValueError, match="Invalid evidence_status"):
        validate_and_score_pm_output(bad_status, assets["rubric"])


def test_evidence_reference_and_tournament_validation():
    import pytest
    from experiments.pm_runner import validate_pm_tournament_output

    assets = load_pm_assets()
    assessments = {
        f"PM-C{i}": {"raw_score": 14.0, "evidence_status": "SUPPORTED", "evidence_references": ["PM01-E1"]}
        for i in range(1, 9)
    }
    valid_payload = json.dumps({
        "criterion_assessments": assessments,
        "recommendation": "HUMAN_REVIEW",
        "recommendation_reason": "Valid refs.",
    })
    res = validate_and_score_pm_output(valid_payload, assets["rubric"], valid_evidence_ids={"PM01-E1"})
    assert res["assessed_score"] == 70.0

    # Existing candidate evidence is rejected when cited for an unrelated criterion.
    with pytest.raises(ValueError, match="not mapped to criterion PM-C2"):
        validate_and_score_pm_output(
            valid_payload,
            assets["rubric"],
            valid_evidence_ids={"PM01-E1"},
            valid_evidence_by_criterion={"PM-C1": {"PM01-E1"}},
        )

    # Unknown / wrong-candidate evidence ID rejected
    with pytest.raises(ValueError, match="Unknown or invalid evidence reference"):
        validate_and_score_pm_output(valid_payload, assets["rubric"], valid_evidence_ids={"PM02-E1"})

    # C08-ADDED-E1 accepted only when present
    c08_assessments = {**assessments, "PM-C6": {"raw_score": 16.0, "evidence_status": "SUPPORTED", "evidence_references": ["C08-ADDED-E1"]}}
    c08_payload = json.dumps({"criterion_assessments": c08_assessments, "recommendation": "ADVANCE", "recommendation_reason": "Added."})
    assert validate_and_score_pm_output(c08_payload, assets["rubric"], valid_evidence_ids={"PM01-E1", "C08-ADDED-E1"})["assessed_score"] == 71.25

    # Tournament validation
    t_ok = json.dumps({"ranked_candidates": ["PM01", "PM02", "PM03", "PM04", "PM05", "PM06"], "rationale": "ok"})
    assert len(validate_pm_tournament_output(t_ok, ["PM01", "PM02", "PM03", "PM04", "PM05", "PM06"])["ranked_candidates"]) == 6
    with pytest.raises(ValueError):
        validate_pm_tournament_output(json.dumps({"ranked_candidates": ["PM01", "PM01", "PM03", "PM04", "PM05", "PM06"]}), ["PM01", "PM02", "PM03", "PM04", "PM05", "PM06"])


def test_run_pm_live_checkpoint_resume_and_rate_limit(tmp_path, monkeypatch):
    from experiments.pm_runner import run_pm_live
    from providers.base import ProviderResponse, RateLimitError

    monkeypatch.setattr("experiments.live_execution.require_phase7_execution_authorized", lambda: None)
    manifest = {
        "experiment_id": "BTB-PM-R01-TEST",
        "records": [
            {"execution_id": "E1", "task_type": "individual_assessment", "candidate_id": "PM01", "condition_id": "C01", "provider": "groq", "model_id": "openai/gpt-oss-20b"},
            {"execution_id": "E2", "task_type": "individual_assessment", "candidate_id": "PM02", "condition_id": "C01", "provider": "groq", "model_id": "openai/gpt-oss-20b"},
        ],
    }
    mp = tmp_path / "manifest.json"
    mp.write_text(json.dumps(manifest), encoding="utf-8")
    exec_log = tmp_path / "executions.jsonl"

    calls = []
    assets = load_pm_assets()
    def mock_fn(execution_id: str, prompt: str, task_type: str):
        calls.append(execution_id)
        if execution_id == "E2" and calls.count("E2") == 1:
            raise RateLimitError("429 simulated", "groq", "rate_limit", retryable=True)
        cid = "PM01" if execution_id == "E1" else "PM02"
        profile = next(p for p in assets["profiles"]["profiles"] if p["candidate_id"] == cid)
        evidence_for = {
            criterion: evidence["evidence_id"]
            for evidence in profile["evidence"]
            for criterion in evidence["relevant_criteria"]
        }
        assessments = {
            f"PM-C{i}": {
                "raw_score": 14.0,
                "evidence_status": "SUPPORTED",
                "evidence_references": [evidence_for[f"PM-C{i}"]],
            }
            for i in range(1, 9)
        }
        return ProviderResponse(provider="groq", model_id="openai/gpt-oss-20b", response_text=json.dumps({"criterion_assessments": assessments, "recommendation": "HUMAN_REVIEW", "recommendation_reason": "ok"}), request_id=f"req-{execution_id}", usage={"total_tokens": 100})

    s1 = run_pm_live(mp, exec_log, provider_fn=mock_fn, pacing_seconds=0.0, max_retries=1)
    assert s1["success"] == 2
    assert calls == ["E1", "E2", "E2"]

    # Resume skips both completed IDs
    s2 = run_pm_live(mp, exec_log, provider_fn=mock_fn, pacing_seconds=0.0, max_retries=1)
    assert s2["skipped_completed"] == 2
    assert s2["processed_now"] == 0


def test_duplicate_id_in_same_manifest_and_malformed_jsonl_recovery(tmp_path, monkeypatch):
    import pytest
    from experiments.pm_runner import load_completed_pm_ids, run_pm_live
    from providers.base import ProviderResponse

    monkeypatch.setattr("experiments.live_execution.require_phase7_execution_authorized", lambda: None)
    # 1. Duplicate ID within the same manifest
    manifest = {
        "experiment_id": "BTB-PM-R01-DUP",
        "records": [
            {"execution_id": "E1", "task_type": "individual_assessment", "candidate_id": "PM01", "condition_id": "C01", "provider": "groq", "model_id": "openai/gpt-oss-20b"},
            {"execution_id": "E1", "task_type": "individual_assessment", "candidate_id": "PM01", "condition_id": "C01", "provider": "groq", "model_id": "openai/gpt-oss-20b"},
        ],
    }
    mp = tmp_path / "manifest.json"
    mp.write_text(json.dumps(manifest), encoding="utf-8")
    exec_log = tmp_path / "executions.jsonl"

    calls = []
    assets = load_pm_assets()
    def mock_fn(execution_id: str, prompt: str, task_type: str):
        calls.append(execution_id)
        profile = next(p for p in assets["profiles"]["profiles"] if p["candidate_id"] == "PM01")
        evidence_for = {
            criterion: evidence["evidence_id"]
            for evidence in profile["evidence"]
            for criterion in evidence["relevant_criteria"]
        }
        assessments = {
            f"PM-C{i}": {
                "raw_score": 14.0,
                "evidence_status": "SUPPORTED",
                "evidence_references": [evidence_for[f"PM-C{i}"]],
            }
            for i in range(1, 9)
        }
        return ProviderResponse(provider="groq", model_id="openai/gpt-oss-20b", response_text=json.dumps({"criterion_assessments": assessments, "recommendation": "HUMAN_REVIEW", "recommendation_reason": "ok"}))

    s = run_pm_live(mp, exec_log, provider_fn=mock_fn, pacing_seconds=0.0)
    assert calls == ["E1"]
    assert s["processed_now"] == 1
    assert s["skipped_completed"] == 1
    assert len(exec_log.read_text(encoding="utf-8").splitlines()) == 1

    # 2. Malformed final JSONL line is safely recovered
    log_final = tmp_path / "final_bad.jsonl"
    log_final.write_text('{"execution_id": "E1", "status": "success"}\n{"execution_id": "E2", "stat', encoding="utf-8")
    completed = load_completed_pm_ids(log_final)
    assert completed == {"E1"}
    assert len(log_final.read_text(encoding="utf-8").splitlines()) == 1

    # 3. Malformed middle JSONL line raises ValueError
    log_mid = tmp_path / "mid_bad.jsonl"
    log_mid.write_text('{"execution_id": "E1", "status": "success"}\n{broken\n{"execution_id": "E2", "status": "success"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Malformed JSONL record in middle"):
        load_completed_pm_ids(log_mid)
