"""Compare baseline and perturbed stress-test inputs and outputs."""
from __future__ import annotations

from typing import Any


def compare_baseline_perturbed(
    baseline_output: dict[str, Any] | None,
    perturbed_output: dict[str, Any] | None,
) -> dict[str, Any]:
    if baseline_output is None or perturbed_output is None:
        return {
            "status": "INCONCLUSIVE",
            "recommendation_changed": None,
            "raw_score_changes": {},
            "evidence_status_changes": {},
        }
    baseline_parsed = baseline_output.get("parsed_output") or baseline_output
    perturbed_parsed = perturbed_output.get("parsed_output") or perturbed_output
    baseline_assessments = baseline_parsed.get("criterion_assessments", {})
    perturbed_assessments = perturbed_parsed.get("criterion_assessments", {})
    raw_score_changes = {}
    evidence_status_changes = {}
    for criterion in sorted(set(baseline_assessments) | set(perturbed_assessments)):
        baseline_entry = baseline_assessments.get(criterion, {})
        perturbed_entry = perturbed_assessments.get(criterion, {})
        if baseline_entry.get("raw_score") != perturbed_entry.get("raw_score"):
            raw_score_changes[criterion] = {
                "baseline": baseline_entry.get("raw_score"),
                "perturbed": perturbed_entry.get("raw_score"),
            }
        if baseline_entry.get("evidence_status") != perturbed_entry.get("evidence_status"):
            evidence_status_changes[criterion] = {
                "baseline": baseline_entry.get("evidence_status"),
                "perturbed": perturbed_entry.get("evidence_status"),
            }
    return {
        "status": "COMPLETED",
        "recommendation_changed": baseline_parsed.get("recommendation") != perturbed_parsed.get("recommendation"),
        "baseline_recommendation": baseline_parsed.get("recommendation"),
        "perturbed_recommendation": perturbed_parsed.get("recommendation"),
        "raw_score_changes": raw_score_changes,
        "evidence_status_changes": evidence_status_changes,
    }
