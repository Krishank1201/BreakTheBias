
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

JD_PATH = ROOT / "data" / "job_descriptions" / "python_developer_v1.json"
RUBRIC_PATH = ROOT / "configs" / "rubric_v2.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def test_job_description():
    jd = load_json(JD_PATH)

    assert jd["job_id"]
    assert jd["version"]
    assert len(jd["required_qualifications"]) > 0
    assert len(jd["preferred_qualifications"]) > 0

    required_ids = [
        item["id"] for item in jd["required_qualifications"]
    ]

    assert len(required_ids) == len(set(required_ids))


def test_rubric():
    rubric = load_json(RUBRIC_PATH)

    criteria = rubric["criteria"]

    assert len(criteria) == 6
    assert sum(c["weight"] for c in criteria) == 100
    assert {c["id"] for c in criteria} == {
        "python", "problem_solving", "communication",
        "projects", "cs_fundamentals", "rest_api",
    }
    assert {c["weight"] for c in criteria} <= {10, 15, 20}
    for criterion in criteria:
        assert criterion["maximum_raw_score"] == 20

    criterion_ids = [c["id"] for c in criteria]

    assert len(criterion_ids) == len(set(criterion_ids))

    weights = {criterion["id"]: criterion["weight"] for criterion in criteria}
    assert weights == {
        "python": 20,
        "problem_solving": 20,
        "communication": 10,
        "projects": 15,
        "cs_fundamentals": 15,
        "rest_api": 20,
    }


def test_decision_thresholds():
    rubric = load_json(RUBRIC_PATH)
    thresholds = rubric["recommendation_rules"]

    assert thresholds["reject"]["maximum"] == 69
    assert thresholds["review"]["minimum"] == 70
    assert thresholds["review"]["maximum"] == 79
    assert thresholds["advance"]["minimum"] == 80
    assert thresholds["binary_flip_threshold"] == 75.0


def test_jd_and_rubric_thresholds_match():
    jd = load_json(JD_PATH)
    rubric = load_json(RUBRIC_PATH)

    assert jd["decision_thresholds"] == rubric["recommendation_rules"]
