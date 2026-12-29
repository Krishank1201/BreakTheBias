"""Shared pytest fixtures for non-destructive test isolation."""

from __future__ import annotations

from pathlib import Path

import pytest

from experiments import live_execution


@pytest.fixture(autouse=True)
def isolate_production_audit_log(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect live-execution audit logging to a per-test temp file.

    Preserves fail-closed authorization checks while preventing test runs from
    appending synthetic BLOCKED events to results/audit/live_execution_attempts.jsonl.
    """
    isolated_path = tmp_path / "isolated_live_execution_attempts.jsonl"
    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", isolated_path)
    return isolated_path
