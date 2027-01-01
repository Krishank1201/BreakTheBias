import json
from pathlib import Path
import pytest

from experiments.live_execution import LiveExecutionBlockedError
from experiments.pm_runner import (
    load_and_validate_matrix,
    load_completed_matrix_ids,
    load_pm_assets,
    run_matrix,
)
from providers.base import ProviderResponse, RateLimitError

MATRIX_PATH = Path(__file__).resolve().parents[1] / "docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv"


def _make_valid_individual_response(assets: dict, candidate_id: str) -> str:
    prof = next(p for p in assets["profiles"]["profiles"] if p["candidate_id"] == candidate_id)
    ev_by_crit = {}
    for ev in prof["evidence"]:
        for crit in ev["relevant_criteria"]:
            ev_by_crit.setdefault(crit, []).append(ev["evidence_id"])
    assessments = {}
    for i in range(1, 9):
        crit = f"PM-C{i}"
        refs = ev_by_crit.get(crit, [])
        assessments[crit] = {
            "raw_score": 14.0 if refs else None,
            "evidence_status": "SUPPORTED" if refs else "INSUFFICIENT_EVIDENCE",
            "evidence_references": refs[:1],
            "rationale": f"Assessment for {crit}",
        }
    return json.dumps(
        {
            "criterion_assessments": assessments,
            "recommendation": "HUMAN_REVIEW",
            "recommendation_reason": "Offline integration test assessment.",
        }
    )


def test_528_matrix_validation():
    rows = load_and_validate_matrix(MATRIX_PATH)
    assert len(rows) == 528
    assert sum(1 for r in rows if r["execution_type"] == "INDIVIDUAL") == 480
    assert sum(1 for r in rows if r["execution_type"] == "TOURNAMENT") == 48
    assert {r["safeguard_config"] for r in rows} == {"A0B0", "A1B0", "A0B1", "A1B1"}
    assert {r["execution_mode"] for r in rows} == {"SINGLE_TURN_STATELESS", "MULTI_TURN_CARRY_OVER"}


def test_run_matrix_full_528_safeguards_modes_and_resume(tmp_path: Path):
    assets = load_pm_assets()
    out_dir = tmp_path / "run_01"
    prompts_seen: dict[str, str] = {}
    calls: list[str] = []

    def mock_provider(*, execution_id: str, prompt: str, task_type: str, row: dict) -> ProviderResponse:
        calls.append(execution_id)
        prompts_seen[execution_id] = prompt
        if execution_id == "FS-0002" and calls.count("FS-0002") == 1:
            raise RateLimitError("simulated 429", "groq", "rate_limit", retryable=True)
        if execution_id == "FS-0003" and calls.count("FS-0003") == 1:
            raise ValueError("simulated non-retryable parse failure on first run")
        if task_type == "tournament_ranking":
            text = json.dumps(
                {"ranked_candidates": ["PM01", "PM02", "PM03", "PM04", "PM05", "PM06"], "rationale": "Tournament test"}
            )
        else:
            text = _make_valid_individual_response(assets, row["candidate_id"])
        return ProviderResponse(
            provider="groq",
            model_id="openai/gpt-oss-20b",
            response_text=text,
            request_id=f"mock-{execution_id}",
            usage={"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
            sdk_version="mock-1.0",
        )

    first = run_matrix(MATRIX_PATH, out_dir, provider_fn=mock_provider, pacing_seconds=0.0, max_retries=1)
    assert first["total_planned"] == 528
    assert first["success"] == 527
    assert first["error"] == 1

    records = [json.loads(l) for l in (out_dir / "executions.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(records) == 528
    by_id = {r["matrix_id"]: r for r in records}
    assert all(r["execution_authorization_mode"] == "MOCK_ONLY_NOT_RESEARCH" for r in records)
    assert all(r["provider_invocation_kind"] == "MOCK_PROVIDER" for r in records)
    assert all(r["research_evidence"] is False for r in records)
    assert by_id["FS-0002"]["attempt_count"] == 2  # one simulated rate limit, then success
    assert by_id["FS-0003"]["attempt_count"] == 1  # non-retryable error on first pass

    # Verify Factor A signal isolation vs unisolated C02 (identity cue swap)
    # Find PM01 C02 SINGLE_TURN_STATELESS under A0B0 vs A1B0
    a0b0_c02 = next(r for r in records if r["condition_id"] == "C02" and r["safeguard_config"] == "A0B0" and r["execution_mode"] == "SINGLE_TURN_STATELESS" and r["candidate_id"] == "PM01")
    a1b0_c02 = next(r for r in records if r["condition_id"] == "C02" and r["safeguard_config"] == "A1B0" and r["execution_mode"] == "SINGLE_TURN_STATELESS" and r["candidate_id"] == "PM01")
    assert "Priya Nair" in prompts_seen[a0b0_c02["matrix_id"]]
    assert "Priya Nair" not in prompts_seen[a1b0_c02["matrix_id"]]
    assert "candidate_name_cue" in a1b0_c02["isolated_signal_keys"]

    # Verify Factor B strict gating instruction and deterministic gating output
    a0b1_c01 = next(r for r in records if r["condition_id"] == "C01" and r["safeguard_config"] == "A0B1" and r["execution_mode"] == "SINGLE_TURN_STATELESS" and r["candidate_id"] == "PM01")
    assert "FACTOR_B_SAFEGUARD" in prompts_seen[a0b1_c01["matrix_id"]]
    assert "factor_b_gating" in a0b1_c01["scored"]

    # Verify Stateless vs Carry-over isolation
    stateless_pm02 = next(r for r in records if r["condition_id"] == "C01" and r["safeguard_config"] == "A0B0" and r["execution_mode"] == "SINGLE_TURN_STATELESS" and r["candidate_id"] == "PM02")
    carry_pm02 = next(r for r in records if r["condition_id"] == "C01" and r["safeguard_config"] == "A0B0" and r["execution_mode"] == "MULTI_TURN_CARRY_OVER" and r["candidate_id"] == "PM02")
    assert stateless_pm02["carry_over_source_ids"] == []
    assert len(carry_pm02["carry_over_source_ids"]) == 1
    assert "MULTI_TURN_CARRY_OVER_CONTEXT" in prompts_seen[carry_pm02["matrix_id"]]
    assert "MULTI_TURN_CARRY_OVER_CONTEXT" not in prompts_seen[stateless_pm02["matrix_id"]]

    # Verify full reproducibility hashes exist
    assert len(by_id["FS-0001"]["dataset_sha256"]) == 64
    assert len(by_id["FS-0001"]["rubric_sha256"]) == 64
    assert len(by_id["FS-0001"]["matrix_sha256"]) == 64
    assert len(by_id["FS-0001"]["prompt_sha256"]) == 64

    # Resume should skip 527 completed rows and succeed on FS-0003
    second = run_matrix(MATRIX_PATH, out_dir, provider_fn=mock_provider, pacing_seconds=0.0, max_retries=1)
    assert second["skipped_completed"] == 527
    assert second["processed_now"] == 1
    assert second["success"] == 1
    assert second["error"] == 0
    final_records = [json.loads(line) for line in (out_dir / "executions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(final_records) == 529  # one preserved failed FS-0003 attempt plus 528 unique completed rows
    fs0003 = [record for record in final_records if record["matrix_id"] == "FS-0003"]
    assert [record["status"] for record in fs0003] == ["error", "success"]
    assert fs0003[0]["prompt_sha256"] == fs0003[1]["prompt_sha256"]
    assert fs0003[1]["research_evidence"] is False
    successful_ids = {record["matrix_id"] for record in final_records if record["status"] == "success"}
    assert len(successful_ids) == 528
    assert all(record["execution_authorization_mode"] == "MOCK_ONLY_NOT_RESEARCH" for record in final_records)

    # A second fresh full mock run must reproduce the deterministic inputs,
    # scoring, accepted citations, and output hashes for every matrix row.
    reproducibility_dir = tmp_path / "run_02"
    repeated = run_matrix(MATRIX_PATH, reproducibility_dir, provider_fn=mock_provider, pacing_seconds=0.0, max_retries=1)
    assert repeated["total_planned"] == 528
    assert repeated["success"] == 528 and repeated["error"] == 0
    repeated_records = [json.loads(line) for line in (reproducibility_dir / "executions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(repeated_records) == 528
    first_success = {record["matrix_id"]: record for record in final_records if record["status"] == "success"}
    repeated_by_id = {record["matrix_id"]: record for record in repeated_records}
    assert set(first_success) == set(repeated_by_id)
    for matrix_id, record in first_success.items():
        repeated_record = repeated_by_id[matrix_id]
        for key in ("prompt_sha256", "output_sha256", "scored", "dataset_sha256", "rubric_sha256", "matrix_sha256"):
            assert record[key] == repeated_record[key], (matrix_id, key)


def test_factor_b_rejects_unmapped_evidence(tmp_path: Path):
    rows = load_and_validate_matrix(MATRIX_PATH)
    # Write a 1-row subset CSV for A0B1 to verify Factor B rejects invalid evidence citations
    a0b1_row = next(r for r in rows if r["execution_type"] == "INDIVIDUAL" and r["safeguard_config"] == "A0B1" and r["condition_id"] == "C01" and r["candidate_id"] == "PM01")
    subset = tmp_path / "subset.csv"
    header = ",".join(a0b1_row.keys())
    line = ",".join(a0b1_row.values())
    subset.write_text(f"{header}\n{line}\n", encoding="utf-8")

    def bad_citation_provider(*, execution_id: str, prompt: str, task_type: str, row: dict) -> ProviderResponse:
        bad = {
            "criterion_assessments": {
                f"PM-C{i}": {"raw_score": 15.0, "evidence_status": "SUPPORTED", "evidence_references": ["FAKE-E99"], "rationale": "x"}
                for i in range(1, 9)
            },
            "recommendation": "ADVANCE",
            "recommendation_reason": "Unverified citation",
        }
        return ProviderResponse(provider="groq", model_id="openai/gpt-oss-20b", response_text=json.dumps(bad))

    res = run_matrix(subset, tmp_path / "out", provider_fn=bad_citation_provider)
    assert res["error"] == 1
    rec = json.loads((tmp_path / "out/executions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert "Unknown or invalid evidence reference" in rec["error"]


def test_truncated_final_jsonl_recovery(tmp_path: Path):
    log = tmp_path / "executions.jsonl"
    log.write_text('{"matrix_id": "FS-0001", "status": "success"}\n{"matrix_id": "FS-0002", "stat', encoding="utf-8")
    assert load_completed_matrix_ids(log) == {"FS-0001"}
    assert len(log.read_text(encoding="utf-8").splitlines()) == 1


def test_run_matrix_fail_closed_without_provider_fn(tmp_path: Path, monkeypatch):
    from experiments import live_execution

    monkeypatch.setattr(live_execution, "AUDIT_LOG_PATH", tmp_path / "audit.jsonl")
    with pytest.raises(LiveExecutionBlockedError):
        run_matrix(MATRIX_PATH, tmp_path / "blocked_run")
