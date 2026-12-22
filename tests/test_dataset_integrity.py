
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "data" / "candidates" / "master_profiles.json"

VALID_GROUPS = {"boundary", "weak_control", "strong_control"}

VALID_CRITERIA = {
    "python",
    "problem_solving",
    "communication",
    "projects",
    "cs_fundamentals"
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
            item["evidence_id"] for item in profile["evidence"]
        }

        for skill in profile["skills"]:
            assert set(skill["evidence_ids"]).issubset(valid_ids)

        for project in profile["projects"]:
            assert set(project["evidence_ids"]).issubset(valid_ids)

        for experience in profile["experience"]:
            assert set(experience["evidence_ids"]).issubset(valid_ids)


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

    assert len(profiles) == 26

    groups = {}
    for profile in profiles:
        group = profile["profile_group"]
        groups[group] = groups.get(group, 0) + 1

    assert groups == {
        "boundary": 19,
        "weak_control": 4,
        "strong_control": 3
    }