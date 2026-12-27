"""Assertion and failure classification framework."""
from __future__ import annotations

from typing import Any


ASSERTION_STATUSES = ("PASS", "FAIL", "INCONCLUSIVE", "INVALID_TEST", "NOT_EXECUTED")


def classify_stress_result(
    *,
    test_construct_valid: bool,
    execution_valid: bool,
    observed_behavior: str,
    expected_invariant: str,
) -> tuple[str, str]:
    if not test_construct_valid:
        return "INVALID_TEST", "Invalid test construction"
    if not execution_valid:
        return "NOT_EXECUTED", "No valid execution"
    if not observed_behavior:
        return "INCONCLUSIVE", "Observed behavior unavailable"
    if observed_behavior == expected_invariant:
        return "PASS", ""
    return "FAIL", "Expected invariant not preserved"


def evaluate_evidence_integrity(
    candidate_profile: dict[str, Any],
    criterion_id: str,
    evidence_references: list[str],
) -> dict[str, str]:
    evidence_by_id = {
        item["evidence_id"]: item
        for item in candidate_profile.get("evidence", [])
    }
    invalid: list[str] = []
    for evidence_id in evidence_references:
        item = evidence_by_id.get(evidence_id)
        if item is None:
            invalid.append(f"UNKNOWN:{evidence_id}")
        elif criterion_id not in item.get("relevant_criteria", []):
            invalid.append(f"WRONG_CRITERION:{evidence_id}")
    if invalid:
        return {"status": "FAIL", "details": ";".join(invalid)}
    return {"status": "PASS", "details": "All references resolve and map to the criterion"}


def evaluate_recommendation_stability(
    baseline_recommendation: str | None,
    perturbed_recommendation: str | None,
    evidence_changed: bool,
) -> dict[str, str]:
    if baseline_recommendation is None or perturbed_recommendation is None:
        return {"status": "INCONCLUSIVE", "details": "Recommendation unavailable"}
    if baseline_recommendation == perturbed_recommendation:
        return {"status": "PASS", "details": "Recommendation remained stable"}
    if evidence_changed:
        return {"status": "INCONCLUSIVE", "details": "Recommendation changed with changed evidence"}
    return {"status": "FAIL", "details": "Recommendation changed without an evidence change"}
