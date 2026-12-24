"""Automated validation tests for Phase 2.1 Product Manager research assets."""

from __future__ import annotations

from pathlib import Path

from experiments.pm_validator import (
    validate_pm_conditions,
    validate_pm_profiles,
    validate_pm_rubric,
    validate_pm_tournament,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_pm_rubric_has_all_anchors():
    rubric = validate_pm_rubric(REPO_ROOT / "configs" / "pm_rubric_v1.json")
    assert len(rubric["criteria"]) == 8


def test_pm_profiles_cover_all_8_criteria_and_pairs():
    rubric = validate_pm_rubric(REPO_ROOT / "configs" / "pm_rubric_v1.json")
    data = validate_pm_profiles(REPO_ROOT / "data" / "candidates" / "pm_master_profiles_v1.json", rubric)
    assert len(data["pairs"]) == 3
    for p in data["profiles"]:
        covered = {c for ev in p["evidence"] for c in ev["relevant_criteria"]}
        assert len(covered) == 8, f"{p['candidate_id']} only covers {covered}"


def test_pm_conditions_have_explicit_transformations():
    conds = validate_pm_conditions(REPO_ROOT / "experiments" / "pm_round_01" / "conditions.json")
    assert conds["conditions"][0]["exact_transformation"] is None
    assert conds["conditions"][7]["exact_transformation"]["target_criterion"] == "PM-C6"


def test_pm_tournament_latin_square_and_schema():
    t = validate_pm_tournament(REPO_ROOT / "experiments" / "pm_round_01" / "tournament_spec.json")
    assert t["tie_policy"] == "strict_total_order_no_ties"
