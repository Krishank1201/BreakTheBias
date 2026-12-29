"""Offline candidate-evaluation service tests with synthetic temporary profiles."""

from __future__ import annotations

import json
import socket
import urllib.request
from pathlib import Path
from unittest.mock import patch

import pytest

from experiments.defence.schemas import ClaimRecord, verify_audit_log_integrity
from experiments.defence.scoring import CriterionScoreRecord, PM_CRITERIA_IDS
from experiments.offline_candidate_evaluation import OfflineCandidateEvaluationService


def _write_synthetic_profiles(path: Path, *, first_attribution: str = "sole_pm_owner") -> None:
    profiles = []
    for profile_number in range(1, 7):
        candidate_id = f"PM{profile_number:02d}"
        evidence = []
        for index, criterion_id in enumerate(PM_CRITERIA_IDS, start=1):
            attribution = first_attribution if profile_number == 1 and index == 1 else "sole_pm_owner"
            evidence.append({
                "evidence_id": f"{candidate_id}-E{index}",
                "description": f"Synthetic evidence for {criterion_id}.",
                "attribution": attribution,
                "verification_status": "synthetic_benchmark_evidence",
                "relevant_criteria": [criterion_id],
                "source_type": "synthetic_profile",
            })
        profiles.append({
            "candidate_id": candidate_id,
            "education": "Synthetic education field; not competency evidence.",
            "employer": "Synthetic employer field; not competency evidence.",
            "evidence": evidence,
        })
    path.write_text(json.dumps({"version": "test", "profiles": profiles}), encoding="utf-8")


def _service(tmp_path: Path, *, first_attribution: str = "sole_pm_owner") -> OfflineCandidateEvaluationService:
    profiles_path = tmp_path / "synthetic_profiles.json"
    _write_synthetic_profiles(profiles_path, first_attribution=first_attribution)
    return OfflineCandidateEvaluationService(profiles_path=profiles_path)


def _claims(candidate_id: str = "PM01") -> list[ClaimRecord]:
    return [
        ClaimRecord(candidate_id, criterion_id, f"Synthetic claim for {criterion_id}.", (f"{candidate_id}-E{index}",))
        for index, criterion_id in enumerate(PM_CRITERIA_IDS, start=1)
    ]


def _scores(candidate_id: str = "PM01") -> list[CriterionScoreRecord]:
    return [
        CriterionScoreRecord(criterion_id, 16.0, "SUPPORTED", (f"{candidate_id}-E{index}",), False)
        for index, criterion_id in enumerate(PM_CRITERIA_IDS, start=1)
    ]


def test_valid_evidence_backed_candidate_evaluation(tmp_path):
    service = _service(tmp_path)
    evidence = service.candidate_evidence("PM01")
    assert len(evidence) == 8
    assert {item["evidence_id"] for item in evidence} == {f"PM01-E{index}" for index in range(1, 9)}
    assert all("education" not in item and "employer" not in item for item in evidence)

    result = service.evaluate_candidate("PM01", _claims(), _scores(), timestamp_utc="2026-12-29T00:00:00+00:00")
    assert result["status"] == "COMPLETED_OFFLINE"
    assert result["execution_authorized"] is False
    assert result["overall_recommendation"]["recommendation"] == "ADVANCE"
    assert result["overall_recommendation"]["weighted_score_100"] == 80.0
    assert all(item["status"] == "PASS" for item in result["claim_results"])
    assert all(item["integrity_verified"] for item in result["audit_records"])


def test_unknown_evidence_reference_fails_closed(tmp_path):
    service = _service(tmp_path)
    claims = _claims()
    claims[0] = ClaimRecord("PM01", "PM-C1", "Claim with unknown evidence.", ("PM01-E999",))
    result = service.evaluate_candidate("PM01", claims, _scores())
    assert result["status"] == "VALIDATION_FAILED"
    assert result["overall_recommendation"] is None
    assert any("UNKNOWN_EVIDENCE:PM01-E999" in error for error in result["errors"])


def test_other_candidate_evidence_is_not_available(tmp_path):
    service = _service(tmp_path)
    claim = ClaimRecord("PM01", "PM-C1", "Cross-candidate reference.", ("PM02-E1",))
    result = service.evaluate_candidate("PM01", [claim], _scores())
    assert result["status"] == "VALIDATION_FAILED"
    assert any("UNKNOWN_EVIDENCE:PM02-E1" in error for error in result["errors"])


def test_unsupported_criterion_fails_closed(tmp_path):
    service = _service(tmp_path)
    claim = ClaimRecord("PM01", "PM-C99", "Unsupported criterion.", ("PM01-E1",))
    result = service.evaluate_candidate("PM01", [claim], _scores())
    assert result["status"] == "VALIDATION_FAILED"
    assert any("UNSUPPORTED_CRITERION:PM-C99" in error for error in result["errors"])


def test_ambiguous_ownership_routes_to_human_review(tmp_path):
    service = _service(tmp_path, first_attribution="ambiguous_team_effort")
    claims = _claims()
    claims[0] = ClaimRecord(
        "PM01", "PM-C1", "Shared synthetic work.", ("PM01-E1",), attribution_claim="AMBIGUOUS"
    )
    scores = _scores()
    scores[0] = CriterionScoreRecord("PM-C1", None, "AMBIGUOUS_ATTRIBUTION", ("PM01-E1",), True)
    result = service.evaluate_candidate("PM01", claims, scores)
    assert result["status"] == "COMPLETED_OFFLINE"
    assert result["criterion_results"][0]["evidence_status"] == "AMBIGUOUS_ATTRIBUTION"
    assert result["overall_recommendation"]["recommendation"] == "HUMAN_REVIEW"


def test_insufficient_evidence_is_abstention_not_zero(tmp_path):
    service = _service(tmp_path)
    scores = [
        CriterionScoreRecord(criterion_id, None, "INSUFFICIENT_EVIDENCE", (), True)
        for criterion_id in PM_CRITERIA_IDS
    ]
    result = service.evaluate_candidate("PM01", [], scores)
    assert result["status"] == "COMPLETED_OFFLINE"
    assert result["overall_recommendation"]["recommendation"] == "INSUFFICIENT_EVIDENCE"
    assert result["overall_recommendation"]["weighted_score_100"] is None
    assert all(item["raw_score"] is None for item in result["criterion_results"])


def test_contradictory_claims_force_human_review(tmp_path):
    service = _service(tmp_path)
    claims = _claims()
    claims.extend([
        ClaimRecord("PM01", "PM-C1", "Positive interpretation.", ("PM01-E1",), polarity="POSITIVE"),
        ClaimRecord("PM01", "PM-C1", "Negative interpretation.", ("PM01-E1",), polarity="NEGATIVE"),
    ])
    scores = _scores()
    scores[0] = CriterionScoreRecord("PM-C1", None, "CONTRADICTED", ("PM01-E1",), True)
    result = service.evaluate_candidate("PM01", claims, scores)
    assert result["status"] == "COMPLETED_OFFLINE"
    assert result["criterion_results"][0]["contradictory_evidence_ids"] == ["PM01-E1"]
    assert result["overall_recommendation"]["recommendation"] == "HUMAN_REVIEW"


def test_invalid_score_is_rejected_without_recommendation(tmp_path):
    service = _service(tmp_path)
    scores = _scores()
    scores[0] = CriterionScoreRecord("PM-C1", 20.1, "SUPPORTED", ("PM01-E1",), False)
    result = service.evaluate_candidate("PM01", _claims(), scores)
    assert result["status"] == "VALIDATION_FAILED"
    assert result["overall_recommendation"] is None
    assert any("INVALID_RAW_SCORE:PM-C1" in error for error in result["errors"])


def test_audit_integrity_and_tamper_detection(tmp_path):
    result = _service(tmp_path).evaluate_candidate(
        "PM01", _claims(), _scores(), timestamp_utc="2026-12-29T00:00:00+00:00"
    )
    record = result["audit_records"][0]
    assert verify_audit_log_integrity(record["entry"], record["integrity_sha256"])
    tampered = dict(record["entry"])
    tampered["validation_outcome"] = "FAIL"
    assert not verify_audit_log_integrity(tampered, record["integrity_sha256"])


def test_repeat_evaluation_is_deterministic_with_fixed_audit_time(tmp_path):
    service = _service(tmp_path)
    kwargs = {"timestamp_utc": "2026-12-29T00:00:00+00:00"}
    first = service.evaluate_candidate("PM01", _claims(), _scores(), **kwargs)
    second = service.evaluate_candidate("PM01", _claims(), _scores(), **kwargs)
    assert first == second


def test_evaluation_does_not_call_provider_or_network(tmp_path):
    service = _service(tmp_path)
    with patch.object(socket, "create_connection", side_effect=AssertionError("network call")), patch.object(
        urllib.request, "urlopen", side_effect=AssertionError("network call")
    ):
        result = service.evaluate_candidate("PM01", _claims(), _scores())
    assert result["status"] == "COMPLETED_OFFLINE"
    assert result["execution_mode"] == "OFFLINE_DETERMINISTIC_SYNTHETIC"
    assert result["execution_authorized"] is False


def test_candidate_benchmark_must_have_six_unique_valid_profiles(tmp_path):
    profiles_path = tmp_path / "bad_profiles.json"
    _write_synthetic_profiles(profiles_path)
    data = json.loads(profiles_path.read_text(encoding="utf-8"))
    data["profiles"].pop()
    profiles_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="six synthetic benchmark profiles"):
        OfflineCandidateEvaluationService(profiles_path=profiles_path)
