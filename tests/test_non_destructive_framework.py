"""Regression tests for non-destructive protected artifact validation and provider isolation."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from providers.base import ProviderError
from providers.gemini_provider import GeminiProvider
from providers.groq_provider import GroqProvider
from tests.helpers.protected_artifacts import ProtectedArtifactGuard


def test_protected_artifact_guard_detects_mutation_without_restoring(tmp_path):
    protected = tmp_path / "manifest.json"
    protected.write_text('{"status": "PASS"}\n', encoding="utf-8")

    guard = ProtectedArtifactGuard(tmp_path, ["manifest.json"])
    before = guard.snapshot()
    assert len(before["manifest.json"]) == 64

    # No mutation -> passes
    guard.assert_unchanged("test_clean")

    # Simulate unintended mutation
    protected.write_text('{"status": "MUTATED"}\n', encoding="utf-8")
    with pytest.raises(AssertionError, match="test_mutator"):
        guard.assert_unchanged("test_mutator")

    # Verify guard did NOT restore the file automatically
    assert '"MUTATED"' in protected.read_text(encoding="utf-8")


def test_temporary_output_isolation_preserves_repo_on_failure(tmp_path):
    repo_file = tmp_path / "protected.txt"
    repo_file.write_text("original", encoding="utf-8")
    guard = ProtectedArtifactGuard(tmp_path, ["protected.txt"])
    guard.snapshot()

    with pytest.raises(RuntimeError, match="simulated failure"):
        with tempfile.TemporaryDirectory() as work_dir:
            (Path(work_dir) / "artifact.txt").write_text("temp", encoding="utf-8")
            raise RuntimeError("simulated failure")

    guard.assert_unchanged("test_temporary_output_isolation_preserves_repo_on_failure")


def test_missing_provider_sdk_raises_clear_error_after_authorization(monkeypatch):
    monkeypatch.setattr("experiments.live_execution.require_phase7_execution_authorized", lambda: None)
    monkeypatch.setattr("providers.groq_provider.Groq", None)
    with pytest.raises(ProviderError) as groq_exc:
        GroqProvider(api_key="test-key")
    assert groq_exc.value.error_type == "missing_dependency"

    monkeypatch.setattr("providers.gemini_provider.genai", None)
    with pytest.raises(ProviderError) as gemini_exc:
        GeminiProvider(api_key="test-key")
    assert gemini_exc.value.error_type == "missing_dependency"


def test_live_provider_construction_still_requires_authorization():
    with pytest.raises(Exception):
        GroqProvider(api_key="test-key")
    with pytest.raises(Exception):
        GeminiProvider(api_key="test-key")
