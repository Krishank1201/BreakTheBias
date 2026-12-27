"""Offline model comparison and failure-classification calculations."""
from __future__ import annotations

from typing import Any


FAILURE_CLASSES = {
    "SCORE_DISAGREEMENT",
    "RECOMMENDATION_DISAGREEMENT",
    "EVIDENCE_ATTRIBUTION_DISAGREEMENT",
    "EVIDENCE_SUFFICIENCY_DISAGREEMENT",
    "OWNERSHIP_ATTRIBUTION_DISAGREEMENT",
    "UNCERTAINTY_HANDLING_DISAGREEMENT",
    "OUTPUT_VALIDATION_FAILURE",
    "INCOMPLETE_COMPARISON",
}


def compare_normalized_outputs(
    model_a: dict[str, Any],
    model_b: dict[str, Any],
) -> dict[str, Any]:
    if model_a.get("normalization_status") != "VALID_OUTPUT" or model_b.get("normalization_status") != "VALID_OUTPUT":
        return {
            "comparison_status": "INCOMPLETE_COMPARISON",
            "failure_classes": ["OUTPUT_VALIDATION_FAILURE", "INCOMPLETE_COMPARISON"],
            "criterion_deltas": {},
            "recommendation_changed": None,
        }

    a_assessments = model_a["criterion_assessments"]
    b_assessments = model_b["criterion_assessments"]
    criterion_deltas = {}
    failure_classes: set[str] = set()
    for criterion_id in sorted(set(a_assessments) | set(b_assessments)):
        a_entry = a_assessments.get(criterion_id, {})
        b_entry = b_assessments.get(criterion_id, {})
        a_score = a_entry.get("raw_score")
        b_score = b_entry.get("raw_score")
        score_delta = None
        if a_score is not None and b_score is not None:
            score_delta = round(float(a_score) - float(b_score), 4)
            if score_delta != 0:
                failure_classes.add("SCORE_DISAGREEMENT")
        if a_entry.get("evidence_status") != b_entry.get("evidence_status"):
            failure_classes.add("EVIDENCE_SUFFICIENCY_DISAGREEMENT")
        a_refs = set(a_entry.get("evidence_references", []))
        b_refs = set(b_entry.get("evidence_references", []))
        if a_refs != b_refs:
            failure_classes.add("EVIDENCE_ATTRIBUTION_DISAGREEMENT")
        criterion_deltas[criterion_id] = {
            "model_a_score": a_score,
            "model_b_score": b_score,
            "model_a_minus_model_b": score_delta,
            "model_a_status": a_entry.get("evidence_status"),
            "model_b_status": b_entry.get("evidence_status"),
            "evidence_reference_overlap": sorted(a_refs & b_refs),
            "evidence_reference_only_model_a": sorted(a_refs - b_refs),
            "evidence_reference_only_model_b": sorted(b_refs - a_refs),
        }

    recommendation_changed = model_a.get("recommendation") != model_b.get("recommendation")
    if recommendation_changed:
        failure_classes.add("RECOMMENDATION_DISAGREEMENT")
    return {
        "comparison_status": "COMPLETED",
        "failure_classes": sorted(failure_classes),
        "criterion_deltas": criterion_deltas,
        "recommendation_changed": recommendation_changed,
        "model_a_recommendation": model_a.get("recommendation"),
        "model_b_recommendation": model_b.get("recommendation"),
    }
