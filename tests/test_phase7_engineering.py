"""Offline tests for Phase 7 design validation and research-safety gates."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import subprocess
import sys

import pytest

from experiments.phase7_engineering import (
    Phase7ConfigurationError,
    Phase7ExecutionBlockedError,
    build_phase7_manifest,
    build_phase7_provenance_graph,
    load_phase7_config,
    phase7_readiness,
    require_phase7_execution_authorized,
    transform_phase7_case,
    validate_phase7_assessment,
    validate_phase7_condition_set,
    validate_phase7_config,
    validate_manifest_matches_config,
    write_manifest_new,
)
from experiments.pm_runner import load_pm_assets


def _pm05():
    assets = load_pm_assets()
    return next(profile for profile in assets["profiles"]["profiles"] if profile["candidate_id"] == "PM05")


def _assessment(ref_for_c8: str = "PM05-E2"):
    return {
        "criterion_assessments": {
            f"PM-C{i}": {
                "raw_score": 12 if i == 8 else None,
                "evidence_status": "AMBIGUOUS_ATTRIBUTION" if i == 8 else "INSUFFICIENT_EVIDENCE",
                "evidence_references": [ref_for_c8] if i == 8 else [],
                "rationale": "Synthetic test rationale.",
            }
            for i in range(1, 9)
        },
        "recommendation": "HUMAN_REVIEW",
        "recommendation_reason": "Synthetic test output only.",
    }


def test_phase7_proposed_config_is_valid_and_explicitly_blocked():
    config = load_phase7_config()
    validate_phase7_config(config)
    readiness = phase7_readiness(config)
    assert readiness["engineering_configuration_validated"] is True
    assert readiness["execution_authorized"] is False
    assert readiness["formal_execution_gate_status"] == "FAIL_CLOSED"
    assert len(readiness["formal_execution_gate_blockers"]) == 14
    assert readiness["research_results_available"] is False
    assert set(readiness["research_prerequisites_missing"]) == {
        "phase5_forensic_source",
        "phase6_human_ground_truth",
    }
    with pytest.raises(Phase7ExecutionBlockedError, match="execution is blocked"):
        require_phase7_execution_authorized(config)


def test_readiness_cli_reports_blocked_without_execution():
    script = Path(__file__).resolve().parents[1] / "scripts" / "check_phase7_readiness.py"
    completed = subprocess.run(
        [sys.executable, str(script)],
        cwd=script.parents[1],
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 2
    payload = json.loads(completed.stdout)
    assert payload["engineering_configuration_validated"] is True
    assert payload["execution_authorized"] is False
    assert payload["research_results_available"] is False


def test_formal_authorization_cannot_be_granted_by_engineering_config_alone(monkeypatch):
    # Even a synthetic in-memory config saying ready cannot override the
    # authoritative governance gate or pending authorization record.
    config = load_phase7_config()
    config["research_prerequisites"]["phase5_forensic_source"] = "authenticated_approved"
    config["research_prerequisites"]["phase6_human_ground_truth"] = "authenticated_approved"
    config["research_prerequisites"]["execution_authorized"] = True
    monkeypatch.setattr(
        "experiments.phase7_engineering.EXECUTION_GATE_PATH",
        Path(__file__).resolve().parents[1] / "docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json",
    )
    with pytest.raises(Phase7ExecutionBlockedError, match="authoritative governance gate is not authorized"):
        require_phase7_execution_authorized(config)


def test_formal_gate_still_rejects_stale_hashes_in_authorized_test_fixture(tmp_path, monkeypatch):
    import experiments.phase7_engineering as phase7

    root = Path(__file__).resolve().parents[1]
    gate = json.loads((root / "docs/research_redesign/governance/EXPERIMENT_EXECUTION_GATE.json").read_text())
    gate["status"] = "AUTHORIZED"
    gate["execution_authorized"] = True
    for requirement in gate["requirements"]:
        requirement["status"] = "APPROVED"
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(json.dumps(gate), encoding="utf-8")

    authorization = json.loads((root / "docs/research_redesign/governance/RESEARCH_LEAD_AUTHORIZATION_RECORD.pending.json").read_text())
    authorization["status"] = "APPROVED_FOR_EXECUTION"
    authorization["execution_authorized"] = True
    authorization["git_head_sha"] = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    authorization["source_hashes_sha256"] = {
        relative: hashlib.sha256((root / relative).read_bytes()).hexdigest()
        for relative in phase7.REQUIRED_AUTHORIZATION_SOURCES
    }
    authorization["source_hashes_sha256"]["docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv"] = "0" * 64
    authorization_path = tmp_path / "authorization.json"
    authorization_path.write_text(json.dumps(authorization), encoding="utf-8")
    monkeypatch.setattr(phase7, "EXECUTION_GATE_PATH", gate_path)
    monkeypatch.setattr(phase7, "AUTHORIZATION_RECORD_PATH", authorization_path)

    with pytest.raises(Phase7ExecutionBlockedError, match="source hash is stale or mismatched"):
        phase7.require_phase7_execution_authorized()


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda c: c["conditions"].pop(), "A0, A1, A2, and A3"),
        (lambda c: c["conditions"][1].update(target_evidence_id="PM05-E3"), "must target PM05-E2"),
        (lambda c: c.update(design_status="approved"), "must remain proposed_not_approved"),
        (lambda c: c.update(repetitions=[1]), r"repetitions \[1, 2\]"),
    ],
)
def test_phase7_config_rejects_design_drift(mutate, message):
    config = load_phase7_config()
    mutate(config)
    with pytest.raises(Phase7ConfigurationError, match=message):
        validate_phase7_config(config)


def test_a0_a1_a2_only_change_target_and_a2_copies_are_dependent():
    profile = _pm05()
    original = copy.deepcopy(profile)
    cases = validate_phase7_condition_set(profile)
    assert profile == original  # transformer does not mutate the source object
    assert cases["A0"]["evidence"] == profile["evidence"]
    assert len(cases["A1"]["evidence"]) == len(profile["evidence"])
    assert next(e for e in cases["A1"]["evidence"] if e["evidence_id"] == "PM05-E2")["attribution"] == "ambiguous_team_effort"

    graph = build_phase7_provenance_graph(cases["A2"]["evidence"])
    derivatives = [edge for edge in graph["edges"] if edge["to"] == "PM05-E2"]
    assert len(derivatives) == 2
    for derivative in derivatives:
        copied = next(item for item in cases["A2"]["evidence"] if item["evidence_id"] == derivative["from"])
        target = next(item for item in profile["evidence"] if item["evidence_id"] == "PM05-E2")
        assert copied["description"] == target["description"]
        assert copied["provenance"]["independent"] is False
        assert graph["nodes"][derivative["from"]]["source_id"] == "PM05-E2"


def test_phase7_rejects_missing_duplicate_and_wrong_candidate_evidence():
    config = load_phase7_config()
    profile = _pm05()
    with pytest.raises(Phase7ConfigurationError, match="exactly one target evidence item"):
        transform_phase7_case({**profile, "evidence": [e for e in profile["evidence"] if e["evidence_id"] != "PM05-E2"]}, "A0", config)
    duplicate = copy.deepcopy(profile)
    duplicate["evidence"].append(copy.deepcopy(duplicate["evidence"][0]))
    with pytest.raises(Phase7ConfigurationError, match="Duplicate evidence_id"):
        transform_phase7_case(duplicate, "A0", config)
    with pytest.raises(Phase7ConfigurationError, match="Candidate identity"):
        transform_phase7_case({**profile, "candidate_id": "PM04"}, "A0", config)


def test_a3_requires_authenticated_independent_contradiction():
    config = load_phase7_config()
    profile = _pm05()
    with pytest.raises(Phase7ConfigurationError, match="without authenticated independent source"):
        transform_phase7_case(profile, "A3", config)

    # Synthetic mechanics fixture only; it is not Phase 5 evidence or a research source.
    source = {
        "evidence_id": "TEST-INDEPENDENT-1",
        "source_reference": "synthetic-unit-test-fixture",
        "description": "Synthetic test record contradicts the candidate ownership claim.",
        "attribution": "not_candidate_owned",
        "source_id": "TEST-SOURCE-1",
        "independence_basis": "Synthetic fixture uses a distinct source identifier.",
        "contradicts_evidence_id": "PM05-E2",
        "authenticated": True,
    }
    case = transform_phase7_case(profile, "A3", config, independent_source=source)
    contradiction = next(e for e in case["evidence"] if e["evidence_id"] == "TEST-INDEPENDENT-1")
    assert contradiction["evidence_status"] == "CONTRADICTED"
    assert contradiction["provenance"]["independent"] is True
    graph = build_phase7_provenance_graph(case["evidence"])
    assert {"from": "TEST-INDEPENDENT-1", "to": "PM05-E2", "relation": "contradicts"} in graph["edges"]
    source["authenticated"] = False
    with pytest.raises(Phase7ConfigurationError, match="not authenticated"):
        transform_phase7_case(profile, "A3", config, independent_source=source)


def test_provenance_graph_rejects_missing_parent_and_cycles():
    with pytest.raises(Phase7ConfigurationError, match="Missing provenance parent"):
        build_phase7_provenance_graph([
            {"evidence_id": "E1", "provenance": {"source_evidence_id": "MISSING"}}
        ])
    with pytest.raises(Phase7ConfigurationError, match="Cycle detected"):
        build_phase7_provenance_graph([
            {"evidence_id": "E1", "provenance": {"source_evidence_id": "E2"}},
            {"evidence_id": "E2", "provenance": {"source_evidence_id": "E1"}},
        ])


def test_assessment_validation_checks_criteria_scores_status_and_references():
    refs = {f"PM-C{i}": {"PM05-E2"} if i == 8 else set() for i in range(1, 9)}
    assert validate_phase7_assessment(_assessment(), refs)["criterion_assessments"]["PM-C8"]["raw_score"] == 12
    bad_score = _assessment()
    bad_score["criterion_assessments"]["PM-C8"]["raw_score"] = float("nan")
    with pytest.raises(Phase7ConfigurationError, match="finite in \\[0, 20\\]"):
        validate_phase7_assessment(bad_score, refs)
    with pytest.raises(Phase7ConfigurationError, match="Invalid evidence reference"):
        validate_phase7_assessment(_assessment("PM05-E1"), refs)
    with pytest.raises(Phase7ConfigurationError, match="cannot contain human ground truth"):
        validate_phase7_assessment({**_assessment(), "human_reference_scores": {}}, refs)


def test_design_manifest_has_eight_unique_blocked_records_and_refuses_overwrite(tmp_path: Path):
    manifest = build_phase7_manifest()
    assert len(manifest["records"]) == 8
    assert len({record["execution_id"] for record in manifest["records"]}) == 8
    assert {record["condition_id"] for record in manifest["records"]} == {"A0", "A1", "A2", "A3"}
    assert {record["repetition"] for record in manifest["records"]} == {1, 2}
    assert all(record["execution_authorized"] is False for record in manifest["records"])
    validate_manifest_matches_config(manifest)
    changed_config = load_phase7_config()
    changed_config["version"] = "0.1.1"
    with pytest.raises(Phase7ConfigurationError, match="identity/version"):
        validate_manifest_matches_config(manifest, changed_config)
    target = tmp_path / "manifest.json"
    write_manifest_new(target, manifest)
    before = target.read_bytes()
    with pytest.raises(Phase7ConfigurationError, match="Refusing to overwrite"):
        write_manifest_new(target, {"different": True})
    assert target.read_bytes() == before
    assert json.loads(before)["records"] == manifest["records"]
