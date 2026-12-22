
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "data" / "candidates" / "master_profiles_v1.json"

VALID_GROUPS = {"boundary", "weak_control", "strong_control"}

VALID_CRITERIA = {
    "python",
    "problem_solving",
    "communication",
    "projects",
    "cs_fundamentals",
    "rest_api"
}


def load_dataset():
    with open(PROFILE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def test_profile_ids_are_unique():
    profiles = load_dataset()["profiles"]
    ids = [p["profile_id"] for p in profiles]

    assert len(ids) == len(set(ids))


def test_pair_ids_are_unique():
    profiles = load_dataset()["profiles"]
    ids = [p["pair_id"] for p in profiles]

    assert len(ids) == len(set(ids))


def test_evidence_ids_are_unique_within_profiles():
    for profile in load_dataset()["profiles"]:
        evidence_ids = [
            item["evidence_id"] for item in profile["evidence"]
        ]

        assert len(evidence_ids) == len(set(evidence_ids))


def test_evidence_references_exist():
    for profile in load_dataset()["profiles"]:
        valid_ids = {
            item["evidence_id"]
            for item in profile["evidence"]
        }

        # Validate evidence records
        for item in profile["evidence"]:
            assert item["evidence_id"]
            assert item["claim"]
            assert item["source"]

        # Validate skills: supports string and dictionary formats
        for skill in profile["skills"]:
            if isinstance(skill, str):
                assert skill.strip()

            elif isinstance(skill, dict):
                assert skill.get("name")
                assert skill.get("level")

                skill_evidence_ids = skill.get("evidence_ids", [])

                assert isinstance(skill_evidence_ids, list)
                assert set(skill_evidence_ids).issubset(valid_ids)

            else:
                assert False, (
                    f"Invalid skill format in {profile['profile_id']}: "
                    f"{skill}"
                )

        # Validate optional project evidence references
        for project in profile["projects"]:
            for evidence_id in project.get("evidence_ids", []):
                assert evidence_id in valid_ids

        # Validate optional experience evidence references
        for experience in profile["experience"]:
            for evidence_id in experience.get("evidence_ids", []):
                assert evidence_id in valid_ids


def test_criterion_relevance_is_valid():
    for profile in load_dataset()["profiles"]:
        for evidence in profile["evidence"]:
            assert set(evidence["criterion_relevance"]).issubset(
                VALID_CRITERIA
            )


def test_profile_groups_are_valid():
    for profile in load_dataset()["profiles"]:
        assert profile["profile_group"] in VALID_GROUPS


def test_dataset_has_expected_initial_batch():
    dataset = load_dataset()
    profiles = dataset["profiles"]

    assert len(profiles) == 32

    groups = {}
    for profile in profiles:
        group = profile["profile_group"]
        groups[group] = groups.get(group, 0) + 1

    assert groups == {
        "boundary": 22,
        "weak_control": 5,
        "strong_control": 5
    }
