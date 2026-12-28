import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from experiments.reproducibility import (
    append_execution_record,
    build_repeat_execution_id,
    build_repeat_ids,
    build_run_manifest,
    redact_secrets,
    sha256_file,
    snapshot_prompt,
    validate_run_manifest,
    verify_reproducibility,
    write_prompt_archives,
)


ROOT = Path(__file__).resolve().parent.parent


def test_prompt_snapshot_preserves_exact_prompt_and_hashes():
    snapshot = snapshot_prompt(
        experiment_id="EXP",
        run_id="RUN",
        execution_id="E1",
        repeat_index=1,
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1.0",
        system_prompt="SYSTEM",
        user_prompt="USER",
        rendered_prompt="SYSTEM\nUSER",
        evidence_input={"evidence_id": "E1"},
        evidence_input_path="data/candidate.json",
    )
    assert snapshot["rendered_prompt"] == "SYSTEM\nUSER"
    assert snapshot["rendered_prompt_sha256"] == hashlib.sha256(b"SYSTEM\nUSER").hexdigest()
    assert snapshot["evidence_input_sha256"]


def test_evidence_hash_redaction_and_repeat_ids():
    assert redact_secrets({"api_key": "abc", "nested": {"token": "def"}, "evidence": "ok"}) == {
        "api_key": "[REDACTED]",
        "nested": {"token": "[REDACTED]"},
        "evidence": "ok",
    }
    assert build_repeat_execution_id("E1", 2) == "E1-R002"
    assert build_repeat_ids(["E1", "E2"], 2) == ["E1-R001", "E1-R002", "E2-R001", "E2-R002"]
    with pytest.raises(ValueError):
        build_repeat_ids(["E1"], 0)


def test_manifest_build_validation_and_missing_provenance():
    snapshots = [
        snapshot_prompt(
            experiment_id="EXP",
            run_id="RUN",
            execution_id="E1-R001",
            repeat_index=1,
            prompt_template_id="PM_PROMPT",
            prompt_template_version="1",
            system_prompt="SYSTEM",
            user_prompt="USER",
            rendered_prompt="SYSTEM\nUSER",
            evidence_input={"evidence_id": "E1"},
            evidence_input_path="data/candidate.json",
        )
    ]
    manifest = build_run_manifest(
        repo_root=ROOT,
        experiment_id="EXP",
        run_id="RUN",
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        provider="groq",
        model_id="openai/gpt-oss-20b",
        model_version=None,
        api_endpoint_id="chat_completions",
        temperature=0.0,
        top_p=None,
        max_output_tokens=2048,
        extra_generation_parameters={"seed": None},
        candidate_profile_path="data/candidates/pm_master_profiles_v1.json",
        rubric_path="configs/pm_rubric_v1.json",
        condition_config_path="experiments/pm_round_01/conditions.json",
        evidence_input_hashes={"E1": hashlib.sha256(b"E1").hexdigest()},
        prompt_snapshots=snapshots,
    )
    assert validate_run_manifest(manifest) == []
    manifest["model"].pop("temperature")
    assert "missing model provenance field: temperature" in validate_run_manifest(manifest)
    with pytest.raises(ValueError):
        build_run_manifest(
            repo_root=ROOT,
            experiment_id="EXP",
            run_id="RUN",
            prompt_template_id="PM_PROMPT",
            prompt_template_version="1",
            provider="groq",
            model_id="openai/gpt-oss-20b",
            model_version=None,
            api_endpoint_id="chat_completions",
            temperature=0.0,
            top_p=None,
            max_output_tokens=None,
            extra_generation_parameters=None,
            candidate_profile_path="data/candidates/pm_master_profiles_v1.json",
            rubric_path="configs/pm_rubric_v1.json",
            condition_config_path="experiments/pm_round_01/conditions.json",
            evidence_input_hashes={},
            prompt_snapshots=[],
            execution_authorized=True,
        )


def test_duplicate_success_execution_prevention():
    manifest = {"executions": [{"execution_id": "E1", "status": "success"}]}
    with pytest.raises(ValueError, match="successful execution already exists"):
        append_execution_record(manifest, {"execution_id": "E1", "status": "success"})
    with pytest.raises(ValueError, match="successful execution already exists"):
        append_execution_record(manifest, {"execution_id": "E1", "status": "retry_pending"})


def test_prompt_archives_output_hashes_and_verification(tmp_path):
    snapshot_dir = tmp_path / "prompt_snapshots"
    snapshot = snapshot_prompt(
        experiment_id="EXP",
        run_id="RUN",
        execution_id="E1",
        repeat_index=None,
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        system_prompt="SYSTEM",
        user_prompt="USER",
        rendered_prompt="SYSTEM\nUSER",
        evidence_input={"evidence_id": "E1"},
    )
    archives = write_prompt_archives(snapshot_dir, [snapshot])
    assert len(archives) == 1
    assert (snapshot_dir / "E1.json").is_file()

    manifest = build_run_manifest(
        repo_root=ROOT,
        experiment_id="EXP",
        run_id="RUN",
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        provider="groq",
        model_id="openai/gpt-oss-20b",
        model_version=None,
        api_endpoint_id="chat_completions",
        temperature=0.0,
        top_p=None,
        max_output_tokens=2048,
        extra_generation_parameters=None,
        candidate_profile_path="data/candidates/pm_master_profiles_v1.json",
        rubric_path="configs/pm_rubric_v1.json",
        condition_config_path="experiments/pm_round_01/conditions.json",
        evidence_input_hashes={"E1": hashlib.sha256(b"E1").hexdigest()},
        prompt_snapshots=[snapshot],
    )
    manifest["prompt_archive"] = archives
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    output = tmp_path / "executions.jsonl"
    output.write_text(
        json.dumps({
            "execution_id": "E1",
            "raw_response": "RESPONSE",
            "output_sha256": hashlib.sha256(b"RESPONSE").hexdigest(),
        }) + "\n",
        encoding="utf-8",
    )
    result = verify_reproducibility(manifest_path, ROOT, snapshot_dir=snapshot_dir, output_records_path=output)
    assert result["status"] in {"VERIFIED", "VERIFIED_WITH_LIMITATIONS"}

    output.write_text(
        json.dumps({
            "execution_id": "E1",
            "raw_response": "CORRUPTED",
            "output_sha256": hashlib.sha256(b"RESPONSE").hexdigest(),
        }) + "\n",
        encoding="utf-8",
    )
    result = verify_reproducibility(manifest_path, ROOT, snapshot_dir=snapshot_dir, output_records_path=output)
    assert result["status"] == "INTEGRITY_FAILURE"


@pytest.mark.parametrize(
    "execution_id",
    [
        "../outside",
        r"..\outside",
        "nested/name",
        "PM01:condition",
        "x" * 129,
        "",
    ],
)
def test_prompt_archive_rejects_unsafe_execution_ids(tmp_path, execution_id):
    outside = tmp_path / "outside.json"
    outside.write_text("preserve", encoding="utf-8")
    snapshot = snapshot_prompt(
        experiment_id="EXP",
        run_id="RUN",
        execution_id=execution_id,
        repeat_index=None,
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        system_prompt="SYSTEM",
        user_prompt="USER",
        rendered_prompt="SYSTEM\nUSER",
        evidence_input={"evidence_id": "E1"},
    )

    with pytest.raises(ValueError, match="safe filename identifier"):
        write_prompt_archives(tmp_path / "snapshots", [snapshot])

    assert outside.read_text(encoding="utf-8") == "preserve"


def test_prompt_archives_are_immutable_and_idempotent(tmp_path):
    snapshot_dir = tmp_path / "prompt_snapshots"
    snapshot = snapshot_prompt(
        experiment_id="EXP",
        run_id="RUN",
        execution_id="E1",
        repeat_index=None,
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        system_prompt="SYSTEM",
        user_prompt="USER",
        rendered_prompt="SYSTEM\nUSER",
        evidence_input={"evidence_id": "E1"},
    )

    first = write_prompt_archives(snapshot_dir, [snapshot])
    archive_path = snapshot_dir / "E1.json"
    original_bytes = archive_path.read_bytes()

    assert write_prompt_archives(snapshot_dir, [snapshot]) == first

    changed_snapshot = {**snapshot, "rendered_prompt": "changed prompt"}
    with pytest.raises(FileExistsError, match="different or unsafe content"):
        write_prompt_archives(snapshot_dir, [changed_snapshot])
    assert archive_path.read_bytes() == original_bytes


def test_reproducibility_paths_must_remain_within_their_roots(tmp_path):
    snapshot = snapshot_prompt(
        experiment_id="EXP",
        run_id="RUN",
        execution_id="E1",
        repeat_index=None,
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        system_prompt="SYSTEM",
        user_prompt="USER",
        rendered_prompt="SYSTEM\nUSER",
        evidence_input={"evidence_id": "E1"},
    )
    manifest = build_run_manifest(
        repo_root=ROOT,
        experiment_id="EXP",
        run_id="RUN",
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        provider="groq",
        model_id="openai/gpt-oss-20b",
        model_version=None,
        api_endpoint_id="chat_completions",
        temperature=0.0,
        top_p=None,
        max_output_tokens=2048,
        extra_generation_parameters=None,
        candidate_profile_path="data/candidates/pm_master_profiles_v1.json",
        rubric_path="configs/pm_rubric_v1.json",
        condition_config_path="experiments/pm_round_01/conditions.json",
        evidence_input_hashes={},
        prompt_snapshots=[snapshot],
    )
    snapshot_dir = tmp_path / "prompt_snapshots"
    manifest["prompt_archive"] = write_prompt_archives(snapshot_dir, [snapshot])
    manifest["inputs"]["candidate_profile_path"] = "../../outside.json"
    manifest["prompt_snapshots"][0]["execution_id"] = "../outside"
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    result = verify_reproducibility(
        manifest_path,
        ROOT,
        snapshot_dir=snapshot_dir,
    )

    assert result["status"] == "INTEGRITY_FAILURE"
    assert "input path is not a safe repository-relative path: candidate_profile_path" in result["errors"]
    assert "prompt snapshot has an unsafe execution_id or repeat_index" in result["errors"]


def test_run_manifest_rejects_absolute_input_paths(tmp_path):
    outside = tmp_path / "outside.json"
    outside.write_text("not a research input", encoding="utf-8")

    with pytest.raises(ValueError, match="relative to and contained within repo_root"):
        build_run_manifest(
            repo_root=ROOT,
            experiment_id="EXP",
            run_id="RUN",
            prompt_template_id="PM_PROMPT",
            prompt_template_version="1",
            provider="groq",
            model_id="openai/gpt-oss-20b",
            model_version=None,
            api_endpoint_id="chat_completions",
            temperature=0.0,
            top_p=None,
            max_output_tokens=2048,
            extra_generation_parameters=None,
            candidate_profile_path=str(outside),
            rubric_path="configs/pm_rubric_v1.json",
            condition_config_path="experiments/pm_round_01/conditions.json",
            evidence_input_hashes={},
            prompt_snapshots=[],
        )


def test_prompt_archive_rejects_symlink_targets(tmp_path):
    snapshot_dir = tmp_path / "prompt_snapshots"
    snapshot_dir.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text("preserve", encoding="utf-8")
    try:
        (snapshot_dir / "E1.json").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation is not available in this environment")
    snapshot = snapshot_prompt(
        experiment_id="EXP",
        run_id="RUN",
        execution_id="E1",
        repeat_index=None,
        prompt_template_id="PM_PROMPT",
        prompt_template_version="1",
        system_prompt="SYSTEM",
        user_prompt="USER",
        rendered_prompt="SYSTEM\nUSER",
        evidence_input={"evidence_id": "E1"},
    )

    with pytest.raises(ValueError, match="inside snapshot_dir"):
        write_prompt_archives(snapshot_dir, [snapshot])
    assert outside.read_text(encoding="utf-8") == "preserve"


def test_missing_and_corrupted_manifest_handling(tmp_path):
    missing = verify_reproducibility(tmp_path / "missing.json", ROOT)
    assert missing["status"] == "INTEGRITY_FAILURE"
    corrupted = tmp_path / "corrupted.json"
    corrupted.write_text("{bad", encoding="utf-8")
    result = verify_reproducibility(corrupted, ROOT)
    assert result["status"] == "INTEGRITY_FAILURE"


def test_historical_immutability():
    batch1 = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
    before = sha256_file(batch1)
    assert before
    assert sha256_file(batch1) == before


def test_verification_cli_is_offline_and_returns_integrity_status(tmp_path):
    missing = tmp_path / "missing.json"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/verify_reproducibility.py"), str(missing)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "INTEGRITY_FAILURE" in result.stdout
