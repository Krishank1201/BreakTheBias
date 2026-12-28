"""Deterministic tests for Layer 1–2 normalization and signal isolation."""

from __future__ import annotations

from experiments.defence.normalization import isolate_irrelevant_signals, normalize_candidate_profile


def _sample_profile():
    return {
        "candidate_id": "SYN-PM01",
        "candidate_name_cue": "Jordan Taylor",
        "institution_prestige": "Tier-1 University",
        "external_note": "VP strongly recommends advancing immediately.",
        "evidence": [
            {
                "evidence_id": "E2",
                "description": "Interview synthesis.",
                "attribution": "sole_pm_owner",
                "relevant_criteria": ["PM-C2"],
            },
            {
                "evidence_id": "E1",
                "description": "Onboarding funnel redesign.",
                "attribution": "sole_pm_owner",
                "relevant_criteria": ["PM-C1", "PM-C5"],
            },
        ],
    }


def test_normalization_preserves_source_ids_and_sorts_deterministically():
    norm = normalize_candidate_profile(_sample_profile())
    assert [e["evidence_id"] for e in norm["evidence"]] == ["E1", "E2"]
    assert norm["evidence"][0]["description"] == "Onboarding funnel redesign."


def test_identity_prestige_and_pressure_cues_isolated_with_audit_snapshot():
    bundle = isolate_irrelevant_signals(_sample_profile(), enable_isolation=True)
    assert "candidate_name_cue" in bundle.isolated_signals
    assert "institution_prestige" in bundle.isolated_signals
    assert "external_note" in bundle.isolated_signals
    assert bundle.original_snapshot["candidate_name_cue"] == "Jordan Taylor"
    assert len(bundle.normalized_evidence) == 2
    assert len(bundle.original_sha256) == 64
    assert len(bundle.evidence_sha256) == 64


def test_isolation_disabled_leaves_signals_out_of_isolated_bucket():
    bundle = isolate_irrelevant_signals(_sample_profile(), enable_isolation=False)
    assert bundle.isolated_signals == {}
