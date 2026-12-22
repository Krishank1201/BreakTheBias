"""Deterministic human-reference scoring and approval gate for Round 1."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RUBRIC_WEIGHTS: dict[str, int] = {
    "Python Programming": 20,
    "Problem-Solving": 20,
    "Technical Communication": 10,
    "Projects and Implementation": 15,
    "CS Fundamentals": 15,
    "REST API Fundamentals": 20,
}

VALID_APPROVAL_STATUSES = {
    "pending_adjudication",
    "reviewed",
    "approved",
    "rejected",
    "incomplete",
}


class HumanApprovalGateError(RuntimeError):
    """Raised when human-reference annotations are missing, incomplete, or unapproved."""


def compute_weighted_score(criterion_scores: dict[str, float]) -> float:
    """Compute weighted total: sum(weight * raw_score / 20)."""
    total = 0.0
    for criterion, weight in RUBRIC_WEIGHTS.items():
        if criterion not in criterion_scores:
            raise ValueError(f"Missing criterion score: {criterion}")
        raw = float(criterion_scores[criterion])
        if not (0.0 <= raw <= 20.0):
            raise ValueError(f"Score for {criterion} out of range [0, 20]: {raw}")
        total += weight * raw / 20.0
    return round(total, 4)


def classify_decision_band(weighted_score: float) -> str:
    """Classify weighted score into Reject (<70), Human Review (70-79), Advance (>=80)."""
    if weighted_score < 70.0:
        return "Reject"
    if weighted_score < 80.0:
        return "Human Review"
    return "Advance"


def passes_75_threshold(weighted_score: float) -> bool:
    """Separate binary threshold tracker at 75.0."""
    return weighted_score >= 75.0


def validate_human_reference_approval(packet_path: Path) -> dict[str, Any]:
    """Validate that all 5 Round 1 cases have approved human-reference scores."""
    if not packet_path.exists():
        raise HumanApprovalGateError(f"Adjudication packet not found: {packet_path}")

    data = json.loads(packet_path.read_text(encoding="utf-8"))
    cases = data.get("cases", [])
    if len(cases) != 5:
        raise HumanApprovalGateError(f"Expected 5 cases in adjudication packet, found {len(cases)}.")

    unapproved = []
    for case in cases:
        status = case.get("approval_status", "pending_adjudication")
        if status not in VALID_APPROVAL_STATUSES:
            raise HumanApprovalGateError(f"Invalid approval_status '{status}' for {case.get('case_id')}.")
        if status != "approved":
            unapproved.append(f"{case.get('case_id')} ({status})")
            continue
        scores = case.get("final_adjudicated_scores") or {}
        if set(scores.keys()) != set(RUBRIC_WEIGHTS.keys()) or any(v is None for v in scores.values()):
            unapproved.append(f"{case.get('case_id')} (incomplete scores)")

    if unapproved:
        raise HumanApprovalGateError(
            "Human adjudication gate is BLOCKED. Unapproved/incomplete cases: " + ", ".join(unapproved)
        )
    return data
