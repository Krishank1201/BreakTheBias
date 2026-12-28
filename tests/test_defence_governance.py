"""Fail-closed governance verification for offline defence package."""

from __future__ import annotations

import pytest

from experiments.defence.ablation import require_defence_experiment_authorization
from experiments.live_execution import LiveExecutionBlockedError


def test_defence_experiment_authorization_fails_closed():
    with pytest.raises(LiveExecutionBlockedError):
        require_defence_experiment_authorization(provider="groq", model="openai/gpt-oss-20b")
