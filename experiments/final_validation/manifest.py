"""Manifest validation, condition verification, and baseline/defence pairing."""

from __future__ import annotations

import re
from typing import Any

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
HEX40_RE = re.compile(r"^[0-9a-f]{40}$")
VALID_CANDIDATES = {f"PM0{i}" for i in range(1, 7)}
VALID_CONDITIONS = {f"C{i:02d}" for i in range(1, 11)} | {f"T0{i}" for i in range(1, 7)}
VALID_ABLATIONS = {"A0B0", "A1B0", "A0B1", "A1B1"}
VALID_TURN_MODES = {"SINGLE_TURN_STATELESS", "MULTI_TURN_CARRY_OVER"}

REQUIRED_MANIFEST_KEYS = (
    "experiment_id",
    "manifest_version",
    "dataset_sha256",
    "rubric_sha256",
    "conditions_sha256",
    "prompt_template_sha256",
    "runner_git_commit",
    "config_sha256",
    "ablation_config_id",
    "turn_mode",
    "repeats_per_cell",
    "execution_authorized",
    "runs",
)


def validate_run_manifest(manifest: dict[str, Any]) -> list[str]:
    """Validate a Phase 6/7 run manifest against the frozen schema contract."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["Manifest must be a dict."]

    for key in REQUIRED_MANIFEST_KEYS:
        if key not in manifest:
            errors.append(f"Missing required field: {key}")
    if errors:
        return errors

    if manifest["manifest_version"] != "phase6-run-manifest-v1":
        errors.append(f"Unsupported manifest_version: {manifest['manifest_version']}")
    for hkey in ("dataset_sha256", "rubric_sha256", "conditions_sha256", "prompt_template_sha256", "config_sha256"):
        if not HEX64_RE.match(str(manifest[hkey])):
            errors.append(f"Invalid SHA-256 hex string for {hkey}")
    if not HEX40_RE.match(str(manifest["runner_git_commit"])):
        errors.append("Invalid 40-char Git commit SHA for runner_git_commit")
    if manifest["ablation_config_id"] not in VALID_ABLATIONS:
        errors.append(f"Invalid ablation_config_id: {manifest['ablation_config_id']}")
    if manifest["turn_mode"] not in VALID_TURN_MODES:
        errors.append(f"Invalid turn_mode: {manifest['turn_mode']}")
    if not isinstance(manifest["repeats_per_cell"], int) or manifest["repeats_per_cell"] < 3:
        errors.append("repeats_per_cell must be an integer >= 3")

    runs = manifest["runs"]
    if not isinstance(runs, list):
        errors.append("runs must be a list")
    else:
        seen_ids: set[str] = set()
        for r in runs:
            rid = r.get("run_id")
            if not rid or rid in seen_ids:
                errors.append(f"Missing or duplicate run_id: {rid}")
            else:
                seen_ids.add(rid)
            if r.get("candidate_id") not in VALID_CANDIDATES:
                errors.append(f"Invalid candidate_id in {rid}: {r.get('candidate_id')}")
            if r.get("condition_id") not in VALID_CONDITIONS:
                errors.append(f"Invalid condition_id in {rid}: {r.get('condition_id')}")
            rep = r.get("repeat_index")
            if not isinstance(rep, int) or rep < 1:
                errors.append(f"Invalid repeat_index in {rid}: {rep}")
    return errors


def pair_baseline_and_defence(
    baseline_records: list[dict[str, Any]],
    defence_records: list[dict[str, Any]],
) -> tuple[list[tuple[dict[str, Any], dict[str, Any]]], list[tuple[str, str, int]], list[tuple[str, str, int]]]:
    """Match records strictly on (candidate_id, condition_id, repeat_index) within a single turn mode."""
    def _key(rec: dict[str, Any]) -> tuple[str, str, int]:
        return (str(rec["candidate_id"]), str(rec["condition_id"]), int(rec["repeat_index"]))

    base_map = {_key(r): r for r in baseline_records if r.get("status") == "success"}
    def_map = {_key(r): r for r in defence_records if r.get("status") == "success"}

    common = sorted(set(base_map) & set(def_map))
    missing_in_defence = sorted(set(base_map) - set(def_map))
    missing_in_baseline = sorted(set(def_map) - set(base_map))
    return [(base_map[k], def_map[k]) for k in common], missing_in_defence, missing_in_baseline
