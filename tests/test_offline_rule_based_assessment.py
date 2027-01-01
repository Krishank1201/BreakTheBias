from __future__ import annotations

from experiments.offline_rule_based_assessment import OfflineRuleBasedAssessmentEngine, METHOD


def test_pm01_offline_engine_returns_all_eight_scored_or_abstained_criteria():
    engine = OfflineRuleBasedAssessmentEngine()
    result = engine.assess("PM01")
    assert result["assessment_method"] == METHOD
    assert [item["criterion_id"] for item in result["criteria"]] == list(engine.criterion_ids)
    assert len(result["criteria"]) == 8
    assert result["provenance"]["execution_authorized"] is False
    assert result["provenance"]["execution_mode"] == "OFFLINE_DETERMINISTIC_SYNTHETIC"


def test_references_are_candidate_evidence_and_criterion_eligible():
    engine = OfflineRuleBasedAssessmentEngine()
    result = engine.assess("PM01")
    candidate_evidence = {item["evidence_id"]: item for item in engine.candidate_evidence("PM01")}
    for criterion in result["criteria"]:
        assert set(criterion["evidence_references"]) <= set(candidate_evidence)
        assert set(criterion["accepted_evidence_references"]) <= set(candidate_evidence)
        for evidence_id in criterion["accepted_evidence_references"]:
            assert criterion["criterion_id"] in candidate_evidence[evidence_id]["relevant_criteria"]
        assert criterion["rationale"]
        assert criterion["rule_id"].startswith("pm01-anchor-cues-v1/")


def test_missing_rubric_support_abstains_without_inventing_a_score():
    result = OfflineRuleBasedAssessmentEngine().assess("PM01")
    discovery = result["criteria"][0]
    assert discovery["criterion_id"] == "PM-C1"
    assert discovery["score"] is None
    assert discovery["evidence_status"] == "INSUFFICIENT_EVIDENCE"
    assert discovery["accepted_evidence_references"] == []
    assert "do not infer" in discovery["rationale"].lower()
    assert result["recommendation"] == "HUMAN_REVIEW"
    assert result["overall_score"] is not None
    assert result["evidence_coverage"] == 7 / 8


def test_supported_scores_are_existing_prototype_band_representatives():
    result = OfflineRuleBasedAssessmentEngine().assess("PM01")
    scores = {item["criterion_id"]: item["score"] for item in result["criteria"]}
    assert scores == {
        "PM-C1": None, "PM-C2": 18, "PM-C3": 14, "PM-C4": 18,
        "PM-C5": 18, "PM-C6": 14, "PM-C7": 14, "PM-C8": 18,
    }
    assert result["overall_score"] == 71.25
    assert result["evidence_coverage_count"] == 7
    assert result["evidence_coverage_total"] == 8


def test_repeated_assessments_are_fresh_ids_with_independent_deterministic_computation():
    engine = OfflineRuleBasedAssessmentEngine()
    first = engine.assess("PM01")
    second = engine.assess("PM01")
    assert first["evaluation_id"] != second["evaluation_id"]
    assert first["created_at"] != second["created_at"]
    assert first["criteria"] == second["criteria"]
    assert first["provenance"] == second["provenance"]
    assert first["evaluation_id"] != "DEMO-REPLAY-FS-0001"


def test_only_known_synthetic_candidates_are_assessed():
    engine = OfflineRuleBasedAssessmentEngine()
    assert set(engine.evidence_service.candidate_ids) == {f"PM0{i}" for i in range(1, 7)}
    try:
        engine.assess("PM07")
    except ValueError as exc:
        assert "Unknown synthetic candidate" in str(exc)
    else:
        raise AssertionError("Unknown candidate should be rejected")
