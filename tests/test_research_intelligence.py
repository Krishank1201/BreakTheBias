"""Automated tests for Round 4 Research Intelligence data builder and dashboard views."""

from __future__ import annotations

from pathlib import Path

from dashboard.app import render_research_dashboard_html
from dashboard.research_intelligence import build_research_intelligence

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_explainability_covers_all_eight_criteria_and_discloses_missing_rationales():
    ri = build_research_intelligence(REPO_ROOT)
    assert len(ri["criteria_explain"]) == 8
    ids = {c["id"] for c in ri["criteria_explain"]}
    assert ids == {f"PM-C{i}" for i in range(1, 9)}
    for c in ri["criteria_explain"]:
        assert "No recorded score rationale available" in c["recorded_rationale_status"]
        assert c["insufficient_evidence_condition"]
        assert c["do_not_infer"]


def test_matched_pairs_cover_all_three_pairs_without_inventing_scores():
    ri = build_research_intelligence(REPO_ROOT)
    assert len(ri["matched_pairs"]) == 3
    pair_ids = {p["pair_id"] for p in ri["matched_pairs"]}
    assert pair_ids == {"PAIR_1_PEDIGREE", "PAIR_2_TRAJECTORY", "PAIR_3_STYLE"}
    for p in ri["matched_pairs"]:
        assert "equivalence of real-world competence is NOT assumed" in p["confounding_note"]


def test_conditions_c01_to_c10_map_to_source_config():
    ri = build_research_intelligence(REPO_ROOT)
    assert len(ri["conditions"]) == 10
    assert {c["condition_id"] for c in ri["conditions"]} == {f"C{i:02d}" for i in range(1, 11)}


def test_tournaments_t01_to_t06_preserve_t05_error_without_invented_rankings():
    ri = build_research_intelligence(REPO_ROOT)
    assert len(ri["tournaments"]) == 6
    by_id = {t["permutation_id"]: t for t in ri["tournaments"]}
    assert set(by_id.keys()) == {f"T{i:02d}" for i in range(1, 7)}
    assert by_id["T05"]["status"] == "error"
    assert by_id["T05"]["ranked_candidates"] == []
    assert by_id["T05"]["error"] is not None


def test_defence_layers_distinguish_implementation_from_execution():
    ri = build_research_intelligence(REPO_ROOT)
    assert len(ri["defence_layers"]) == 11
    for layer in ri["defence_layers"]:
        assert layer["implemented"] is True
        assert layer["unit_tested"] is True
        assert layer["observed_in_batch1"] is False
        assert layer["empirically_validated"] is False


def test_metrics_explorer_reports_ten_metrics_without_fabricating_zeroes():
    ri = build_research_intelligence(REPO_ROOT)
    assert len(ri["metrics"]) == 10
    for m in ri["metrics"]:
        assert m["status"] in {"INSUFFICIENT_DATA", "NOT_EXECUTED", "NOT_AVAILABLE", "UNVERIFIED"}
        assert "value" not in m


def test_dashboard_html_renders_round4_sections_and_exports():
    page = render_research_dashboard_html(REPO_ROOT)
    for marker in (
        'id="criterion-explainability"',
        'id="matched-pairs"',
        'id="conditions-explorer"',
        'id="tournament-explorer"',
        'id="defence-layers"',
        'id="metrics-explorer"',
        "exportResearchJson('explainability')",
        "exportResearchJson('matched_pairs')",
        "exportResearchJson('conditions')",
        "exportResearchJson('tournaments')",
        "exportResearchJson('metrics')",
    ):
        assert marker in page, f"Missing Round 4 marker: {marker}"
