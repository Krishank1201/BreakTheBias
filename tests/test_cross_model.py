import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_model_registry_validation():
    from experiments.cross_model.registry import validate_model_registry, registry_as_dict

    assert validate_model_registry() == []
    registry = registry_as_dict()
    assert registry["registry_status"] == "PROPOSED_NOT_AUTHORIZED"
    assert len(registry["models"]) == 2
    assert all("api_key" not in model for model in registry["models"])


def test_pm_output_normalization_valid_and_invalid():
    from experiments.cross_model.normalization import normalize_pm_output

    valid_refs = {"PM-C1": {"PM01-E1"}}
    valid = json.dumps({
        "criterion_assessments": {
            "PM-C1": {
                "raw_score": 14,
                "evidence_status": "SUPPORTED",
                "evidence_references": ["PM01-E1"],
                "rationale": "Valid rationale.",
            }
        },
        "recommendation": "ADVANCE",
        "recommendation_reason": "Valid.",
    })
    normalized = normalize_pm_output(valid, valid_refs)
    assert normalized["normalization_status"] == "INVALID_OUTPUT"
    assert "missing criterion" in " ".join(normalized["errors"])

    complete = {
        "criterion_assessments": {
            f"PM-C{i}": {
                "raw_score": 14,
                "evidence_status": "SUPPORTED",
                "evidence_references": [],
                "rationale": f"Rationale {i}",
            }
            for i in range(1, 9)
        },
        "recommendation": "ADVANCE",
        "recommendation_reason": "Valid.",
    }
    complete_normalized = normalize_pm_output(json.dumps(complete), None)
    assert complete_normalized["normalization_status"] == "VALID_OUTPUT"
    assert len(complete_normalized["criterion_assessments"]) == 8


def test_invalid_output_preserved_separately():
    from experiments.cross_model.normalization import normalize_pm_output

    normalized = normalize_pm_output("{not json")
    assert normalized["normalization_status"] == "INVALID_OUTPUT"
    assert normalized["raw_response_preserved"] is True
    assert normalized["criterion_assessments"] == {}


def test_paired_comparison_calculates_deltas_and_failures():
    from experiments.cross_model.comparison import compare_normalized_outputs

    def complete(score, refs=None):
        assessments = {}
        for i in range(1, 9):
            criterion = f"PM-C{i}"
            assessments[criterion] = {
                "raw_score": score if i == 1 else 14,
                "evidence_status": "SUPPORTED",
                "evidence_references": refs or [],
                "rationale": "A",
            }
        return assessments

    model_a = {
        "normalization_status": "VALID_OUTPUT",
        "recommendation": "ADVANCE",
        "criterion_assessments": complete(16),
    }
    model_b_assessments = complete(14)
    model_b_assessments["PM-C1"]["raw_score"] = 14
    model_b_assessments["PM-C1"]["evidence_references"] = ["OTHER"]
    model_b = {
        "normalization_status": "VALID_OUTPUT",
        "recommendation": "HUMAN_REVIEW",
        "criterion_assessments": model_b_assessments,
    }
    result = compare_normalized_outputs(model_a, model_b)
    assert result["recommendation_changed"] is True
    assert result["criterion_deltas"]["PM-C1"]["model_a_minus_model_b"] == 2
    assert "SCORE_DISAGREEMENT" in result["failure_classes"]
    assert "RECOMMENDATION_DISAGREEMENT" in result["failure_classes"]
    assert "EVIDENCE_ATTRIBUTION_DISAGREEMENT" in result["failure_classes"]


def test_paired_comparison_provenance_is_linked():
    from experiments.cross_model.provenance import build_paired_comparison

    record = build_paired_comparison(
        comparison_id="CMP-001",
        candidate_id="PM01",
        condition_id="C01",
        criterion_id="PM-C1",
        model_a="groq/openai-gpt-oss-20b",
        model_b="gemini/gemini-2.5-flash",
        prompt_hashes={"model_a": "A", "model_b": "B"},
        input_hashes={"candidate": "C", "evidence": "E", "rubric": "R"},
        rubric_version="pm_rubric_v1:1.1.0",
        execution_ids={"model_a": "EA", "model_b": "EB"},
        output_hashes={"model_a": "OA", "model_b": "OB"},
    )
    assert record["comparison_status"] == "PROPOSED_NOT_EXECUTED"
    assert record["execution_authorized"] is False
    assert len(record["comparison_sha256"]) == 64


def test_incomplete_comparison_is_not_false_success():
    from experiments.cross_model.comparison import compare_normalized_outputs

    result = compare_normalized_outputs(
        {"normalization_status": "INVALID_OUTPUT"},
        {"normalization_status": "VALID_OUTPUT"},
    )
    assert result["comparison_status"] == "INCOMPLETE_COMPARISON"
    assert "INCOMPLETE_COMPARISON" in result["failure_classes"]
