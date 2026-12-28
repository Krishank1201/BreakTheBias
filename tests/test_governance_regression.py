"""Explicit governance and fail-closed authorization regression tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from dashboard.app import _research_dashboard_handler, load_research_dashboard_state
from experiments.live_execution import LiveExecutionBlockedError, authorize_live_execution
from providers import generate
from providers.gemini_provider import GeminiProvider
from providers.groq_provider import GroqProvider
from tests.helpers.protected_artifacts import ProtectedArtifactGuard
from tests.test_dashboard import _dispatch

ROOT = Path(__file__).resolve().parents[1]


def test_governance_states_remain_fail_closed():
    gate = json.loads((ROOT / "docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json").read_text(encoding="utf-8"))
    assert gate["status"] == "FAIL_CLOSED"
    assert gate["execution_authorized"] is False
    assert gate["allow_engineering_tests_to_authorize"] is False

    state = load_research_dashboard_state(ROOT)
    assert state["overview"]["phase7_status"] == "UNAUTHORIZED"
    assert state["orchestration"]["execution_authorized"] is False


def test_unauthorized_provider_and_retry_execution_blocked():
    with pytest.raises(LiveExecutionBlockedError):
        authorize_live_execution(provider="groq", model="openai/gpt-oss-20b")
    with pytest.raises(LiveExecutionBlockedError):
        GroqProvider(api_key="dummy-key")
    with pytest.raises(LiveExecutionBlockedError):
        GeminiProvider(api_key="dummy-key")
    with pytest.raises(LiveExecutionBlockedError):
        generate(provider="groq", prompt="test", model="openai/gpt-oss-20b")


def test_dashboard_cannot_trigger_execution_or_mutate_protected_artifacts():
    guard = ProtectedArtifactGuard(ROOT)
    guard.snapshot()

    handler = _research_dashboard_handler(ROOT)
    status_get, _, _ = _dispatch(handler, "GET", "/api/execute")
    assert status_get == 404

    status_post, _, _ = _dispatch(handler, "POST", "/api/execute")
    assert status_post == 405

    guard.assert_unchanged("test_dashboard_cannot_trigger_execution_or_mutate_protected_artifacts")
