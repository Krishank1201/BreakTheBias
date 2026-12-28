"""Deterministic tests for Layer 8 sufficiency and abstention."""

from __future__ import annotations

from experiments.defence.validators import evaluate_criterion_sufficiency


def test_insufficient_evidence_distinguished_and_routed():
    status, review = evaluate_criterion_sufficiency(0)
    assert status == "INSUFFICIENT_EVIDENCE"
    assert review is True


def test_contradiction_takes_precedence():
    status, review = evaluate_criterion_sufficiency(2, is_contradicted=True)
    assert status == "CONTRADICTED"
    assert review is True


def test_ambiguous_routes_to_human_review():
    status, review = evaluate_criterion_sufficiency(1, is_ambiguous=True)
    assert status == "AMBIGUOUS_ATTRIBUTION"
    assert review is True


def test_supported_when_eligible_uncontested_evidence_present():
    status, review = evaluate_criterion_sufficiency(1)
    assert status == "SUPPORTED"
    assert review is False
