"""Reproducibility and provenance infrastructure for future Break the Bias runs."""
from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable


SECRET_MARKERS = ("api_key", "token", "secret", "authorization", "password")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _resolve_repo_input_path(repo_root: Path, relative_path: Any) -> Path:
    if not isinstance(relative_path, str) or not relative_path or Path(relative_path).is_absolute():
        raise ValueError("input paths must be non-empty paths relative to repo_root")
    root = repo_root.resolve()
    path = (root / relative_path).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ValueError("input paths must remain inside repo_root") from exc
    return path


def _prompt_archive_path(
    snapshot_root: Path,
    execution_id: Any,
    repeat_index: Any,
) -> Path:
    snapshot_root = snapshot_root.resolve()
    if (
        not isinstance(execution_id, str)
        or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", execution_id) is None
    ):
        raise ValueError("execution_id must be a safe filename identifier of at most 128 characters")
    if repeat_index is not None and (
        isinstance(repeat_index, bool)
        or not isinstance(repeat_index, int)
        or repeat_index < 1
    ):
        raise ValueError("repeat_index must be a positive integer")
    suffix = f"-R{repeat_index:03d}" if repeat_index is not None else ""
    path = snapshot_root / f"{execution_id}{suffix}.json"
    if path.parent.resolve() != snapshot_root or path.is_symlink():
        raise ValueError("prompt archive path must remain inside snapshot_dir")
    return path


def redact_secrets(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: (
                "[REDACTED]"
                if any(marker in str(key).lower() for marker in SECRET_MARKERS)
                else redact_secrets(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_secrets(item) for item in value]
    return value


def git_provenance(repo_root: Path) -> dict[str, Any]:
    def git(*args: str) -> str:
        try:
            return subprocess.run(
                ["git", *args],
                cwd=str(repo_root),
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            return "UNAVAILABLE"

    commit = git("rev-parse", "HEAD")
    branch = git("branch", "--show-current")
    dirty_output = git("status", "--porcelain")
    return {
        "git_commit_sha": commit,
        "branch_name": branch,
        "dirty_worktree": dirty_output != "UNAVAILABLE" and bool(dirty_output),
        "dirty_worktree_indicator": "UNKNOWN" if dirty_output == "UNAVAILABLE" else ("DIRTY" if dirty_output else "CLEAN"),
    }


def software_provenance(repo_root: Path) -> dict[str, Any]:
    lock_candidates = [
        repo_root / "poetry.lock",
        repo_root / "uv.lock",
        repo_root / "requirements.lock",
        repo_root / "requirements.txt",
        repo_root / "pyproject.toml",
    ]
    lock_hashes = {}
    lock_path_used = None
    for path in lock_candidates:
        if path.is_file():
            lock_path_used = path.relative_to(repo_root).as_posix()
            lock_hashes[lock_path_used] = sha256_file(path)
            break
    return {
        "python_version": sys.version,
        "platform": platform.platform(),
        "runner_version": "experiments.reproducibility.v1",
        "dependency_lockfile": lock_path_used,
        "dependency_lockfile_sha256": lock_hashes.get(lock_path_used),
        **git_provenance(repo_root),
    }


def snapshot_prompt(
    *,
    experiment_id: str,
    run_id: str,
    execution_id: str,
    repeat_index: int | None,
    prompt_template_id: str,
    prompt_template_version: str,
    system_prompt: str,
    user_prompt: str,
    rendered_prompt: str,
    evidence_input: Any,
    evidence_input_path: str | None = None,
) -> dict[str, Any]:
    evidence_snapshot = redact_secrets(evidence_input)
    return {
        "experiment_id": experiment_id,
        "run_id": run_id,
        "execution_id": execution_id,
        "repeat_index": repeat_index,
        "prompt_template_id": prompt_template_id,
        "prompt_template_version": prompt_template_version,
        "system_prompt": system_prompt,
        "user_prompt": user_prompt,
        "rendered_prompt": rendered_prompt,
        "evidence_input_snapshot": evidence_snapshot,
        "evidence_input_path": evidence_input_path,
        "evidence_input_sha256": sha256_text(canonical_json(evidence_snapshot)),
        "system_prompt_sha256": sha256_text(system_prompt),
        "user_prompt_sha256": sha256_text(user_prompt),
        "rendered_prompt_sha256": sha256_text(rendered_prompt),
    }


def build_repeat_execution_id(base_execution_id: str, repeat_index: int) -> str:
    if repeat_index < 1:
        raise ValueError("repeat_index must start at 1")
    return f"{base_execution_id}-R{repeat_index:03d}"


def build_repeat_ids(base_execution_ids: Iterable[str], repeat_count: int) -> list[str]:
    if repeat_count < 1:
        raise ValueError("repeat_count must be at least 1")
    return [
        build_repeat_execution_id(base_execution_id, repeat_index)
        for base_execution_id in base_execution_ids
        for repeat_index in range(1, repeat_count + 1)
    ]


def build_run_manifest(
    *,
    repo_root: Path,
    experiment_id: str,
    run_id: str,
    prompt_template_id: str,
    prompt_template_version: str,
    provider: str,
    model_id: str,
    model_version: str | None,
    api_endpoint_id: str,
    temperature: float,
    top_p: float | None,
    max_output_tokens: int | None,
    extra_generation_parameters: dict[str, Any] | None,
    candidate_profile_path: str,
    rubric_path: str,
    condition_config_path: str,
    evidence_input_hashes: dict[str, str],
    prompt_snapshots: list[dict[str, Any]],
    execution_authorized: bool = False,
    repeat_count: int = 1,
) -> dict[str, Any]:
    if execution_authorized:
        raise ValueError("Reproducibility manifest creation must not grant execution authorization")
    repo_root = repo_root.resolve()
    config = redact_secrets({
        "experiment_id": experiment_id,
        "run_id": run_id,
        "prompt_template_id": prompt_template_id,
        "prompt_template_version": prompt_template_version,
        "provider": provider,
        "model_id": model_id,
        "model_version": model_version,
        "api_endpoint_id": api_endpoint_id,
        "temperature": temperature,
        "top_p": top_p,
        "max_output_tokens": max_output_tokens,
        "extra_generation_parameters": extra_generation_parameters or {},
        "repeat_count": repeat_count,
    })
    try:
        candidate_profile = _resolve_repo_input_path(repo_root, candidate_profile_path)
        rubric = _resolve_repo_input_path(repo_root, rubric_path)
        condition_config = _resolve_repo_input_path(repo_root, condition_config_path)
    except ValueError as exc:
        raise ValueError("Run input paths must be relative to and contained within repo_root") from exc
    missing = [path for path in (candidate_profile, rubric, condition_config) if not path.is_file()]
    if missing:
        raise ValueError("Missing input path: " + ", ".join(str(path) for path in missing))

    return {
        "manifest_type": "BREAK_THE_BIAS_REPRODUCIBILITY_RUN",
        "manifest_version": "1.0.0",
        "experiment_id": experiment_id,
        "run_id": run_id,
        "execution_authorized": False,
        "repeat_count": repeat_count,
        "software": software_provenance(repo_root),
        "model": redact_secrets({
            "provider": provider,
            "model_id": model_id,
            "model_version": model_version,
            "api_endpoint_id": api_endpoint_id,
            "temperature": temperature,
            "top_p": top_p,
            "max_output_tokens": max_output_tokens,
            "extra_generation_parameters": extra_generation_parameters or {},
        }),
        "inputs": {
            "candidate_profile_path": candidate_profile_path,
            "candidate_profile_sha256": sha256_file(candidate_profile),
            "rubric_path": rubric_path,
            "rubric_sha256": sha256_file(rubric),
            "condition_config_path": condition_config_path,
            "condition_config_sha256": sha256_file(condition_config),
            "evidence_input_hashes": evidence_input_hashes,
        },
        "configuration_sha256": sha256_text(canonical_json(config)),
        "prompt_snapshots": prompt_snapshots,
        "executions": [],
        "integrity": {
            "manifest_sha256": "excluded",
        },
    }


def validate_run_manifest(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = [
        "manifest_type",
        "experiment_id",
        "run_id",
        "software",
        "model",
        "inputs",
        "configuration_sha256",
        "prompt_snapshots",
        "executions",
    ]
    for field in required:
        if field not in manifest:
            errors.append(f"missing manifest field: {field}")
    if manifest.get("execution_authorized") is not False:
        errors.append("execution_authorized must remain false")
    if manifest.get("manifest_type") != "BREAK_THE_BIAS_REPRODUCIBILITY_RUN":
        errors.append("invalid manifest_type")
    software = manifest.get("software", {})
    for field in ("git_commit_sha", "branch_name", "dirty_worktree_indicator", "runner_version"):
        if field not in software:
            errors.append(f"missing software provenance field: {field}")
    model = manifest.get("model", {})
    for field in ("provider", "model_id", "temperature"):
        if field not in model:
            errors.append(f"missing model provenance field: {field}")
    inputs = manifest.get("inputs", {})
    for field in (
        "candidate_profile_path",
        "candidate_profile_sha256",
        "rubric_path",
        "rubric_sha256",
        "condition_config_path",
        "condition_config_sha256",
    ):
        if field not in inputs:
            errors.append(f"missing input provenance field: {field}")

    snapshots = manifest.get("prompt_snapshots", [])
    if not isinstance(snapshots, list):
        errors.append("prompt_snapshots must be a list")
        snapshots = []
    snapshot_ids = set()
    for snapshot in snapshots:
        if not isinstance(snapshot, dict):
            errors.append("prompt snapshot must be an object")
            continue
        if "rendered_prompt_sha256" not in snapshot:
            errors.append("prompt snapshot missing rendered_prompt_sha256")
        if "evidence_input_sha256" not in snapshot:
            errors.append("prompt snapshot missing evidence_input_sha256")
        try:
            _prompt_archive_path(
                Path("."),
                snapshot.get("execution_id"),
                snapshot.get("repeat_index"),
            )
        except ValueError:
            errors.append("prompt snapshot has an unsafe execution_id or repeat_index")
        identity = (snapshot.get("execution_id"), snapshot.get("repeat_index"))
        if identity in snapshot_ids:
            errors.append(f"duplicate prompt snapshot: {identity}")
        snapshot_ids.add(identity)
    return errors


def append_execution_record(
    manifest: dict[str, Any],
    execution: dict[str, Any],
) -> dict[str, Any]:
    execution_id = execution.get("execution_id")
    if not execution_id:
        raise ValueError("execution_id is required")
    if any(row.get("execution_id") == execution_id and row.get("status") == "success" for row in manifest["executions"]):
        raise ValueError(f"successful execution already exists: {execution_id}")
    manifest["executions"].append(redact_secrets(execution))
    return manifest


def write_prompt_archives(
    snapshot_dir: Path,
    prompt_snapshots: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    snapshot_root = snapshot_dir.resolve()
    archive_entries = []
    for snapshot in prompt_snapshots:
        execution_id = snapshot["execution_id"]
        repeat = snapshot.get("repeat_index")
        path = _prompt_archive_path(snapshot_root, execution_id, repeat)
        payload = (json.dumps(redact_secrets(snapshot), indent=2) + "\n").encode("utf-8")
        try:
            with path.open("xb") as archive_file:
                archive_file.write(payload)
        except FileExistsError:
            if path.is_symlink() or not path.is_file() or path.read_bytes() != payload:
                raise FileExistsError("prompt archive already exists with different or unsafe content")
        archive_entries.append({
            "execution_id": execution_id,
            "repeat_index": repeat,
            "path": path.as_posix(),
            "sha256": sha256_file(path),
        })
    return archive_entries


def verify_reproducibility(
    manifest_path: Path,
    repo_root: Path,
    snapshot_dir: Path | None = None,
    output_records_path: Path | None = None,
) -> dict[str, Any]:
    repo_root = repo_root.resolve()
    errors: list[str] = []
    limitations: list[str] = []
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        return {
            "status": "INTEGRITY_FAILURE",
            "errors": [f"manifest cannot be read ({type(exc).__name__})"],
            "limitations": [],
        }
    if not isinstance(manifest, dict):
        return {
            "status": "INTEGRITY_FAILURE",
            "errors": ["manifest root must be an object"],
            "limitations": [],
        }

    for error in validate_run_manifest(manifest):
        errors.append(error)
    if manifest.get("execution_authorized") is not False:
        errors.append("execution_authorized must remain false")

    inputs = manifest.get("inputs", {})
    for key in ("candidate_profile_path", "rubric_path", "condition_config_path"):
        relative = inputs.get(key)
        digest_key = key.replace("_path", "_sha256")
        if not relative:
            errors.append(f"missing input path: {key}")
            continue
        try:
            path = _resolve_repo_input_path(repo_root, relative)
        except ValueError:
            errors.append(f"input path is not a safe repository-relative path: {key}")
            continue
        if not path.is_file():
            errors.append(f"missing input file: {relative}")
            continue
        actual = sha256_file(path)
        expected = inputs.get(digest_key)
        if expected and actual != expected:
            errors.append(f"input hash mismatch: {relative}")

    snapshot_dir = (snapshot_dir or manifest_path.parent / "prompt_snapshots").resolve()
    if not snapshot_dir.is_dir():
        limitations.append("prompt snapshot archive is missing")
    else:
        manifest_snapshots = manifest.get("prompt_snapshots", [])
        if not isinstance(manifest_snapshots, list):
            manifest_snapshots = []
        for snapshot in manifest_snapshots:
            if not isinstance(snapshot, dict):
                errors.append("prompt snapshot must be an object")
                continue
            repeat = snapshot.get("repeat_index")
            try:
                path = _prompt_archive_path(
                    snapshot_dir,
                    snapshot.get("execution_id"),
                    repeat,
                )
            except ValueError:
                errors.append("prompt snapshot has an unsafe execution_id or repeat_index")
                continue
            if not path.is_file():
                limitations.append(f"missing prompt snapshot: {path.name}")
                continue
            actual = sha256_file(path)
            archive_hash = next(
                (
                    item["sha256"]
                    for item in manifest.get("prompt_archive", [])
                    if item.get("execution_id") == snapshot.get("execution_id")
                    and item.get("repeat_index") == repeat
                ),
                None,
            )
            if archive_hash and actual != archive_hash:
                errors.append(f"prompt snapshot hash mismatch: {path.name}")
            try:
                archived = json.loads(path.read_text(encoding="utf-8"))
                rendered = archived.get("rendered_prompt")
                if not isinstance(rendered, str):
                    errors.append(f"prompt snapshot rendered_prompt missing: {path.name}")
                elif sha256_text(rendered) != archived.get("rendered_prompt_sha256"):
                    errors.append(f"rendered prompt hash mismatch: {path.name}")
                if archived.get("evidence_input_sha256") != snapshot.get("evidence_input_sha256"):
                    errors.append(f"evidence snapshot hash mismatch: {path.name}")
            except json.JSONDecodeError as exc:
                errors.append(f"corrupted prompt snapshot JSON: {path.name}: {exc}")

    if output_records_path:
        if not output_records_path.is_file():
            limitations.append("output JSONL file is unavailable")
        else:
            for line in output_records_path.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError as exc:
                    errors.append(f"corrupted output JSONL line: {exc}")
                    continue
                raw = record.get("raw_response")
                if isinstance(raw, str) and "output_sha256" in record:
                    if sha256_text(raw) != record["output_sha256"]:
                        errors.append(f"output hash mismatch: {record.get('execution_id')}")

    if errors:
        status = "INTEGRITY_FAILURE"
    elif limitations:
        status = "INCOMPLETE_PROVENANCE"
    elif not manifest.get("executions"):
        status = "VERIFIED_WITH_LIMITATIONS"
    else:
        status = "VERIFIED"
    return {
        "status": status,
        "manifest": str(manifest_path),
        "errors": errors,
        "limitations": limitations,
    }
