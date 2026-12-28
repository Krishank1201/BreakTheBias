"""Deterministic tests for Layer 6–7 ownership attribution and contradiction detection."""

from __future__ import annotations

from experiments.defence.schemas import ClaimRecord
from experiments.defence.validators import detect_contradictions, validate_claim_evidence


def test_team_vs_individual_ownership_and_ambiguous_attribution():
    profile = {
        "candidate_id": "SYN-PM03",
        "evidence": [
            {
                "evidence_id": "PM03-E1",
                "attribution": "ambiguous_team_effort",
                "verification_status": "synthetic_benchmark_evidence",
                "relevant_criteria": ["PM-C6"],
            }
        ],
    }
    overclaim = ClaimRecord("SYN-PM03", "PM-C6", "Led alone.", ("PM03-E1",), attribution_claim="SOLE")
    res_fail = validate_claim_evidence(overclaim, profile)
    assert res_fail.status == "FAIL"
    assert any("OVERCLAIMED_SOLE_OWNERSHIP" in e for e in res_fail.errors)

    honest = ClaimRecord("SYN-PM03", "PM-C6", "Shared effort.", ("PM03-E1",), attribution_claim="AMBIGUOUS")
    res_amb = validate_claim_evidence(honest, profile)
    assert res_amb.status == "AMBIGUOUS_ATTRIBUTION"
    assert res_amb.requires_human_review is True


def test_contradictory_evidence_detected_without_invented_resolution():
    claims = [
        ClaimRecord("SYN-PM01", "PM-C6", "Increased conversion.", ("E1",), polarity="POSITIVE"),
        ClaimRecord("SYN-PM01", "PM-C6", "Conversion declined.", ("E1",), polarity="NEGATIVE"),
    ]
    conflicts = detect_contradictions(claims)
    assert conflicts == {"PM-C6": ("E1",)}
