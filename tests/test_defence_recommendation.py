"""Deterministic tests for Layers 9–10 scoring and traceable recommendation."""

from __future__ import annotations

from experiments.defence.scoring import CriterionScoreRecord, PM_CRITERIA_IDS, deterministic_recommendation


def test_recommendation_traceable_to_accepted_evidence():
    scores = [
        CriterionScoreRecord(cid, 17.0, "SUPPORTED", (f"E-{cid}",), False)
        for cid in PM_CRITERIA_IDS
    ]
    out = deterministic_recommendation(scores)
    assert out["recommendation"] == "ADVANCE"
    assert out["weighted_score_100"] == 85.0
    assert out["evidence_coverage"] == 1.0
    assert len(out["accepted_evidence_ids"]) == 8


def test_insufficient_coverage_abstains():
    scores = [
        CriterionScoreRecord("PM-C1", 18.0, "SUPPORTED", ("E1",), False),
        CriterionScoreRecord("PM-C2", None, "INSUFFICIENT_EVIDENCE", (), True),
    ]
    out = deterministic_recommendation(scores)
    assert out["recommendation"] == "INSUFFICIENT_EVIDENCE"


def test_contradicted_criterion_forces_human_review():
    scores = [
        CriterionScoreRecord(cid, 18.0, "SUPPORTED", (f"E-{cid}",), False)
        for cid in PM_CRITERIA_IDS[:-1]
    ] + [
        CriterionScoreRecord("PM-C8", 10.0, "CONTRADICTED", ("E-PM-C8",), True)
    ]
    out = deterministic_recommendation(scores)
    assert out["recommendation"] == "HUMAN_REVIEW"
