"""Tests for Phase 3A PM execution pipeline, condition transformations, and dry-run."""

from __future__ import annotations

import json
from pathlib import Path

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
