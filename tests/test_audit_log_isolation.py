"""Regression tests proving pytest runs never mutate the production audit log."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from experiments import live_execution
from experiments.live_execution import LiveExecutionBlockedError, authorize_live_execution

REPO_ROOT = Path(__file__).resolve().parent.parent
PROD_AUDIT_LOG = REPO_ROOT / "results" / "audit" / "live_execution_attempts.jsonl"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_blocked_attempt_writes_to_isolated_log_not_production(isolate_production_audit_log: Path):
    before_bytes = PROD_AUDIT_LOG.stat().st_size
    before_sha = _sha256(PROD_AUDIT_LOG)

    with pytest.raises(LiveExecutionBlockedError):
        authorize_live_execution(
            provider="groq",
            model="openai/gpt-oss-20b",
            execution_id="ISOLATION-CHECK-1",
        )

    assert live_execution.AUDIT_LOG_PATH == isolate_production_audit_log
    assert isolate_production_audit_log.exists()
    event = json.loads(isolate_production_audit_log.read_text(encoding="utf-8").splitlines()[0])
    assert event["authorization_outcome"] == "BLOCKED"
    assert event["execution_id"] == "ISOLATION-CHECK-1"

    assert PROD_AUDIT_LOG.stat().st_size == before_bytes
    assert _sha256(PROD_AUDIT_LOG) == before_sha
