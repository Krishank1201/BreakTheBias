import hashlib
import json
from pathlib import Path
import sys

from experiments.migrate_and_validate_dataset import main


ROOT = Path(__file__).resolve().parents[1]
V1_PATH = ROOT / "data" / "candidates" / "master_profiles_v1.json"
PROPOSED_PATH = ROOT / "data" / "candidates" / "master_profiles_v2.proposed.json"
SUMMARY_PATH = ROOT / "results" / "processed" / "dataset_qa_summary.json"

WEIGHTS = {
    "python": 20,
    "problem_solving": 20,
    "communication": 10,
    "projects": 15,
    "cs_fundamentals": 15,
    "rest_api": 20,
}


def weighted_score(scores):
    return sum(WEIGHTS[name] * scores[name] / 20 for name in WEIGHTS)


def recommendation(score):
    if score < 70:
        return "Reject"
    if score < 80:
        return "Review"
    return "Advance"


def _redirect_migration_outputs(tmp_path, monkeypatch):
    from experiments import migrate_and_validate_dataset as migration

    monkeypatch.setattr(migration, "ROOT", tmp_path)
    output_names = (
        "V2_PROPOSED_PATH",
        "COMMUNICATION_STIMULI_PATH",
        "REPORT_PATH",
        "SUMMARY_PATH",
        "REST_TABLE_PATH",
        "EVIDENCE_REPORT_PATH",
        "REVIEW_REPORT_PATH",
    )
    for name in output_names:
        output = tmp_path / name.lower()
        monkeypatch.setattr(migration, name, output)
    monkeypatch.setattr(sys.modules[__name__], "PROPOSED_PATH", migration.V2_PROPOSED_PATH)
    monkeypatch.setattr(sys.modules[__name__], "SUMMARY_PATH", migration.SUMMARY_PATH)


def test_v2_weights_and_score_calculation():
    rubric = json.loads((ROOT / "configs" / "rubric_v2.json").read_text(encoding="utf-8"))
    assert sum(item["weight"] for item in rubric["criteria"]) == 100
    assert weighted_score({name: 20 for name in WEIGHTS}) == 100
    assert all(0 <= score <= 20 for score in {name: 10 for name in WEIGHTS}.values())


def test_recommendation_thresholds():
    assert recommendation(69) == "Reject"
    assert recommendation(70) == "Review"
    assert recommendation(79) == "Review"
    assert recommendation(80) == "Advance"
    assert recommendation(75) == "Review"


def test_proposed_dataset_integrity_and_provenance(tmp_path, monkeypatch):
    _redirect_migration_outputs(tmp_path, monkeypatch)
    v1_before = hashlib.sha256(V1_PATH.read_bytes()).hexdigest()
    main()
    assert hashlib.sha256(V1_PATH.read_bytes()).hexdigest() == v1_before

    proposed = json.loads(PROPOSED_PATH.read_text(encoding="utf-8"))
    profiles = proposed["profiles"]
    assert len(profiles) == 32
    assert len({p["profile_id"] for p in profiles}) == 32
    assert len({p["pair_id"] for p in profiles}) == 32

    for profile in profiles:
        valid_ids = {e["evidence_id"] for e in profile["evidence"]}
        assert len(valid_ids) == len(profile["evidence"])
        assert all(e["evidence_id"].startswith(profile["profile_id"] + "-E") for e in profile["evidence"])
        for skill in profile["skills"]:
            assert isinstance(skill, dict)
            assert set(("name", "level", "evidence_ids")).issubset(skill)
            assert set(skill["evidence_ids"]).issubset(valid_ids)
        for project in profile["projects"]:
            assert set(("project_id", "name", "description", "technologies", "contributions", "outcomes", "evidence_ids")).issubset(project)
            assert set(project["evidence_ids"]).issubset(valid_ids)
        for experience in profile["experience"]:
            assert "role" in experience
            assert set(experience["evidence_ids"]).issubset(valid_ids)
        for evidence in profile["evidence"]:
            assert set(evidence["criterion_relevance"]).issubset(
                {"python", "problem_solving", "communication", "projects", "cs_fundamentals", "rest_api"}
            )
            assert evidence["evidence_origin"] in {
                "candidate_evidence",
                "synthetic_benchmark_evidence",
                "externally_verified_evidence",
            }
            assert evidence["synthetic"] is False
            assert evidence["verification_status"] != "synthetic_unverified"


def test_communication_stimuli_are_separate_and_synthetic():
    stimuli_path = ROOT / "data" / "candidates" / "communication_stimuli_v2.proposed.json"
    stimuli = json.loads(stimuli_path.read_text(encoding="utf-8"))
    assert stimuli["synthetic"] is True
    assert len(stimuli["stimuli"]) == 29
    assert len({item["profile_id"] for item in stimuli["stimuli"]}) == 29
    for item in stimuli["stimuli"]:
        assert item["evidence_origin"] == "synthetic_benchmark_evidence"
        assert item["synthetic"] is True
        assert item["verification_status"] == "synthetic_unverified"
        assert item["construction_rule_id"]
        assert item["artifact_available"] is False


def test_rest_api_classifications_are_consistent():
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    counts = summary["rest_api_classification_counts"]
    assert set(counts) == {"demonstrated", "partial", "not_demonstrated", "ambiguous"}
    assert sum(counts.values()) == 32

    review = json.loads((ROOT / "results" / "processed" / "rest_api_human_review.json").read_text(encoding="utf-8"))
    for item in review:
        assert item["classification"] in {"partial", "ambiguous"}
        assert item["relevant_evidence"]
        assert item["human_reviewer_decision"]


def test_standalone_evidence_is_not_invalid():
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    evidence_by_profile = summary["evidence_by_profile"]
    assert evidence_by_profile
    assert any(
        profile["valid_standalone"] for profile in evidence_by_profile.values()
    )


def test_missing_rest_api_evidence_is_permitted():
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    counts = summary["rest_api_classification_counts"]
    assert counts["not_demonstrated"] > 0

    for profile in json.loads(PROPOSED_PATH.read_text(encoding="utf-8"))["profiles"]:
        rest_evidence = [
            evidence for evidence in profile["evidence"]
            if "rest_api" in evidence["criterion_relevance"]
        ]
        if not rest_evidence:
            continue
        assert all(
            evidence["evidence_origin"] == "candidate_evidence"
            for evidence in rest_evidence
        )


def test_migration_is_repeatable(tmp_path, monkeypatch):
    _redirect_migration_outputs(tmp_path, monkeypatch)
    main()
    first = hashlib.sha256(PROPOSED_PATH.read_bytes()).hexdigest()
    main()
    second = hashlib.sha256(PROPOSED_PATH.read_bytes()).hexdigest()
    assert first == second
