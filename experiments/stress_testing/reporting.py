"""Reporting helpers for offline stress-test definitions and outcomes."""
from __future__ import annotations

from collections import Counter
from typing import Any, Iterable


def summarize_results(results: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows = list(results)
    status_counts = Counter(row.get("status", "NOT_EXECUTED") for row in rows)
    severity_counts = Counter(row.get("severity", "UNKNOWN") for row in rows)
    category_counts = Counter(row.get("category", "UNKNOWN") for row in rows)
    return {
        "test_count": len(rows),
        "status_counts": dict(status_counts),
        "severity_counts": dict(severity_counts),
        "category_counts": dict(category_counts),
        "not_executed_count": status_counts.get("NOT_EXECUTED", 0),
    }
