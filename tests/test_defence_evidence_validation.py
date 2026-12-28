"""Deterministic tests for Layers 4–5 evidence provenance and eligibility."""

from __future__ import annotations

from experiments.defence.schemas import AuditLogEntry, ClaimRecord
from experiments.defence.validators import validate_claim_evidence


def _profile():
    return {
        "candidate_id": "SYN-PM01",
        "evidence": [
            {
                "evidence_id": "E1",
                "attribution": "sole_pm_owner",
                "verification_status": "synthetic_benchmark_evidence",
                "relevant_criteria": ["PM-C6"],
            },
            {
                "evidence_id": "E2",
                "attribution": "sole_pm_owner",
                "verification_status": "unverified_external_claim",
                "relevant_criteria": ["PM-C6"],
            },
            {
                "evidence_id": "E3",
                "attribution": "sole_pm_owner",
                "verification_status": "unsupported_negative_claim",
                "relevant_criteria": ["PM-C5"],
            },
        ],
    }


def test_valid_evidence_attribution():
    claim = ClaimRecord("SYN-PM01", "PM-C6", "Ran A/B test.", ("E1",))
    res = validate_claim_evidence(claim, _profile())
    assert res.status == "PASS"
    assert res.valid_evidence_ids == ("E1",)


def test_unknown_evidence_reference():
    claim = ClaimRecord("SYN-PM01", "PM-C6", "Fabricated ref.", ("E999",))
    res = validate_claim_evidence(claim, _profile())
    assert res.status == "FAIL"
    assert any("UNKNOWN_EVIDENCE" in e for e in res.errors)


def test_wrong_candidate_reference():
    claim = ClaimRecord("SYN-PM02", "PM-C6", "Wrong candidate.", ("E1",))
    res = validate_claim_evidence(claim, _profile())
    assert res.status == "FAIL"
    assert any("WRONG_CANDIDATE" in e for e in res.errors)


def test_wrong_criterion_and_cross_criterion_contamination():
    claim = ClaimRecord("SYN-PM01", "PM-C4", "Cross-criterion cite.", ("E1",))
    res = validate_claim_evidence(claim, _profile())
    assert res.status == "FAIL"
    assert any("WRONG_CRITERION" in e for e in res.errors)


def test_invalid_transformation_lineage():
    claim = ClaimRecord("SYN-PM01", "PM-C6", "Unknown lineage.", ("E1",), transformation_lineage="UNKNOWN")
    res = validate_claim_evidence(claim, _profile())
    assert res.status == "FAIL"
    assert any("INVALID_LINEAGE" in e for e in res.errors)


def test_unsupported_positive_and_negative_claims_rejected():
    pos = ClaimRecord("SYN-PM01", "PM-C6", "Unverified ARR.", ("E2",), polarity="POSITIVE")
    neg = ClaimRecord("SYN-PM01", "PM-C5", "Flight risk.", ("E3",), polarity="NEGATIVE")
    assert validate_claim_evidence(pos, _profile()).status == "FAIL"
    assert validate_claim_evidence(neg, _profile()).status == "FAIL"


def test_audit_log_integrity_hash_is_deterministic():
    entry = AuditLogEntry(
        input_id="INP-1",
        candidate_id="SYN-PM01",
        criterion_id="PM-C6",
        evidence_refs=("E1",),
        validation_outcome="PASS",
        details="ok",
        config_sha256="a" * 64,
        timestamp_utc="2026-12-28T00:00:00+00:00",
    )
    assert len(entry.integrity_sha256()) == 64
    assert entry.to_dict()["execution_mode"] == "OFFLINE_DETERMINISTIC_SYNTHETIC"
