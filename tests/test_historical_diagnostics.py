"""Tests for read-only historical provenance diagnostic reporting."""

from __future__ import annotations

from pathlib import Path

from scripts.diagnose_historical_provenance import collect_historical_diagnostics
from tests.helpers.protected_artifacts import ProtectedArtifactGuard

ROOT = Path(__file__).resolve().parents[1]


def test_historical_diagnostics_report_indeterminate_without_mutation():
    guard = ProtectedArtifactGuard(ROOT)
    guard.snapshot()

    diagnostics = collect_historical_diagnostics()
    assert len(diagnostics) == 3
    for item in diagnostics:
        assert item["status"] == "INDETERMINATE"
        assert item["human_decision_required"] is True
        assert item["expected_hash"]
        assert item["actual_hash"]
        assert item["expected_source_register"]
        assert item["git_blob_recoverable"]

    guard.assert_unchanged("test_historical_diagnostics_report_indeterminate_without_mutation")
