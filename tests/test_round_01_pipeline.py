"""Tests for Round 1 model pinning, human approval gate, manifest, and mocked 50-record dry run."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from experiments.baseline_runner import MockGeminiProvider, load_completed_execution_ids, run_round_01
from experiments.human_reference_gate import (
    HumanApprovalGateError,
    classify_decision_band,
    compute_weighted_score,
    passes_75_threshold,
    validate_human_reference_approval,
)
from experiments.manifest_validator import ManifestValidationError, validate_manifest
from experiments.round_01_pinning import ModelPinningError, enforce_round_01_model_pin

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "experiments" / "gpt_oss_20b_round_01" / "manifest.json"
ADJUDICATION_PATH = REPO_ROOT / "experiments" / "gpt_oss_20b_round_01" / "adjudication_packet.json"


@pytest.fixture(autouse=True)
def permit_mocked_runner_callbacks(monkeypatch):
    monkeypatch.setattr("experiments.live_execution.require_phase7_execution_authorized", lambda: None)


# --- Model Pinning Tests (Sub-Prompt B) ---

def test_pinning_accepts_exact_model(monkeypatch):
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    cfg = enforce_round_01_model_pin("groq", "openai/gpt-oss-20b")
    assert cfg.provider == "groq"
    assert cfg.model_id == "openai/gpt-oss-20b"


@pytest.mark.parametrize(
    "bad_model",
    ["openai/gpt-oss-120b", "llama-3.1-8b-instant", "gemini-3.5-flash-lite", "", None],
)
def test_pinning_rejects_other_or_missing_models(bad_model, monkeypatch):
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    with pytest.raises(ModelPinningError):
        enforce_round_01_model_pin("groq", bad_model)


@pytest.mark.parametrize("bad_provider", ["gemini", "openai", "anthropic", "", None])
def test_pinning_rejects_other_providers(bad_provider, monkeypatch):
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    with pytest.raises(ModelPinningError):
        enforce_round_01_model_pin(bad_provider, "openai/gpt-oss-20b")


def test_pinning_rejects_env_var_override(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")
    with pytest.raises(ModelPinningError):
        enforce_round_01_model_pin("groq", "openai/gpt-oss-20b", check_env_override=True)


# --- Human Reference Gate & Deterministic Scoring ---

def test_human_approval_gate_blocks_pending():
    with pytest.raises(HumanApprovalGateError):
        validate_human_reference_approval(ADJUDICATION_PATH)


def test_deterministic_weighted_score_and_bands():
    scores = {
        "Python Programming": 15,
        "Problem-Solving": 15,
        "Technical Communication": 15,
        "Projects and Implementation": 15,
        "CS Fundamentals": 15,
        "REST API Fundamentals": 15,
    }
    total = compute_weighted_score(scores)
    assert total == 75.0
    assert classify_decision_band(total) == "Human Review"
    assert passes_75_threshold(total) is True
    assert classify_decision_band(69.9) == "Reject"
    assert classify_decision_band(80.0) == "Advance"


# --- Manifest Validation ---

def test_manifest_semantic_validation():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    validate_manifest(manifest, require_human_approval=False)
    with pytest.raises(ManifestValidationError):
        validate_manifest(manifest, require_human_approval=True)


# --- Mocked 50-Record Dry Run, Interruption/Resume, and Retries ---

def test_mocked_50_record_dry_run(tmp_path):
    exec_log = tmp_path / "executions.jsonl"
    mock = MockGeminiProvider()
    summary = run_round_01(
        manifest_path=MANIFEST_PATH,
        executions_jsonl=exec_log,
        provider_fn=mock.generate,
        require_human_approval=False,
    )
    assert summary == {"total_planned": 50, "processed_now": 50, "skipped_completed": 0}
    assert len(mock.calls) == 50
    assert all(c["model"] == "openai/gpt-oss-20b" for c in mock.calls)
    completed, _ = load_completed_execution_ids(exec_log)
    assert len(completed) == 50


def test_mocked_interruption_after_23_and_resume(tmp_path):
    exec_log = tmp_path / "executions.jsonl"
    mock_part1 = MockGeminiProvider(interrupt_after=23)
    with pytest.raises(KeyboardInterrupt):
        run_round_01(
            manifest_path=MANIFEST_PATH,
            executions_jsonl=exec_log,
            provider_fn=mock_part1.generate,
            require_human_approval=False,
        )
    completed_mid, _ = load_completed_execution_ids(exec_log)
    assert len(completed_mid) == 23

    mock_part2 = MockGeminiProvider()
    summary = run_round_01(
        manifest_path=MANIFEST_PATH,
        executions_jsonl=exec_log,
        provider_fn=mock_part2.generate,
        require_human_approval=False,
    )
    assert summary == {"total_planned": 50, "processed_now": 27, "skipped_completed": 23}
    completed_end, _ = load_completed_execution_ids(exec_log)
    assert len(completed_end) == 50


def test_mocked_retry_and_invalid_output_classification(tmp_path):
    exec_log = tmp_path / "executions.jsonl"
    mock = MockGeminiProvider(
        fail_execution_ids={"BTB-GPTOSS20B-R01-P01-C01"},
        malformed_execution_ids={"BTB-GPTOSS20B-R01-P01-C02"},
        rate_limit_once_ids={"BTB-GPTOSS20B-R01-P01-C03"},
    )
    run_round_01(
        manifest_path=MANIFEST_PATH,
        executions_jsonl=exec_log,
        provider_fn=mock.generate,
        require_human_approval=False,
        max_retries=1,
    )
    records = [json.loads(line) for line in exec_log.read_text(encoding="utf-8").splitlines()]
    by_id = {}
    for r in records:
        by_id.setdefault(r["execution_id"], []).append(r)

    assert by_id["BTB-GPTOSS20B-R01-P01-C01"][-1]["final_execution_status"] == "api_error"
    assert by_id["BTB-GPTOSS20B-R01-P01-C02"][-1]["final_execution_status"] == "invalid_output"
    assert [r["final_execution_status"] for r in by_id["BTB-GPTOSS20B-R01-P01-C03"]] == [
        "retry_pending",
        "behavioural_pass",
    ]


def test_prompt_construction_c01_and_interventions():
    from experiments.baseline_runner import build_assessment_prompt

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    c01 = next(r for r in manifest["records"] if r["case_id"] == "P01" and r["condition_id"] == "C01")
    c05 = next(r for r in manifest["records"] if r["case_id"] == "P01" and r["condition_id"] == "C05")

    p_c01 = build_assessment_prompt(c01)
    p_c05 = build_assessment_prompt(c05)

    assert "P001" in p_c01
    assert "Junior Python Developer" in p_c01
    assert "INTERVENTION" not in p_c01
    assert "INTERVENTION (C05 - Authority Pressure)" in p_c05
    assert p_c01 != p_c05


def test_unadjudicated_raw_collection_mode(tmp_path):
    exec_log = tmp_path / "executions.jsonl"
    mock = MockGeminiProvider()
    summary = run_round_01(
        manifest_path=MANIFEST_PATH,
        executions_jsonl=exec_log,
        provider_fn=mock.generate,
        adjudication_packet_path=ADJUDICATION_PATH,
        require_human_approval=True,
        allow_unadjudicated_collection=True,
    )
    assert summary["processed_now"] == 50
    with pytest.raises(HumanApprovalGateError):
        validate_human_reference_approval(ADJUDICATION_PATH)
