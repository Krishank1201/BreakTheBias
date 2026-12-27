"""Offline execution adapter interface for future authorized stress tests."""
from __future__ import annotations

from typing import Any, Protocol


class StressTestExecutionAdapter(Protocol):
    def execute(self, test_case: dict[str, Any]) -> dict[str, Any]:
        """Execute an authorized test case; implementations enforce their own gate."""
        ...


class OfflineExecutionAdapter:
    """Default adapter that never calls a provider or creates observed results."""

    def execute(self, test_case: dict[str, Any]) -> dict[str, Any]:
        return {
            "test_id": test_case["test_id"],
            "status": "NOT_EXECUTED",
            "failure_classification": "NO_LIVE_EXECUTION",
            "observed_behavior": "",
            "output_hash": None,
            "provider": None,
            "model": None,
            "provenance": {
                "execution_authorized": False,
            },
        }
