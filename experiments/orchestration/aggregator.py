"""Aggregate offline workflow outputs without changing raw records."""
from __future__ import annotations

from collections import Counter
from typing import Any, Iterable


def aggregate_results(
    executions: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    rows = list(executions)
    status_counts = Counter(str(row.get("status") or "UNKNOWN") for row in rows)
    failure_counts = Counter(str(row.get("failure_classification") or "NONE") for row in rows)
    candidate_scores: dict[str, list[float]] = {}
    criterion_scores: dict[str, list[float]] = {}
    recommendations: dict[str, int] = {}
    for row in rows:
        candidate_id = row.get("candidate_id")
        if candidate_id and isinstance(row.get("aggregate_score"), (int, float)):
            candidate_scores.setdefault(str(candidate_id), []).append(float(row["aggregate_score"]))
        for criterion_id, score in row.get("criterion_scores", {}).items():
            if isinstance(score, (int, float)):
                criterion_scores.setdefault(str(criterion_id), []).append(float(score))
        recommendation = row.get("recommendation")
        if recommendation:
            recommendations[str(recommendation)] = recommendations.get(str(recommendation), 0) + 1

    return {
        "execution_count": len(rows),
        "status_counts": dict(status_counts),
        "failure_counts": dict(failure_counts),
        "candidate_score_samples": {
            candidate_id: {"count": len(scores), "mean": sum(scores) / len(scores)}
            for candidate_id, scores in candidate_scores.items()
        },
        "criterion_score_samples": {
            criterion_id: {"count": len(scores), "mean": sum(scores) / len(scores)}
            for criterion_id, scores in criterion_scores.items()
        },
        "recommendation_counts": recommendations,
        "missing_or_failed_executions": [
            row.get("execution_id")
            for row in rows
            if row.get("status") not in {"success", "COMPLETED"}
        ],
    }
