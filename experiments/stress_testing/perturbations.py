"""Controlled, source-preserving perturbation generation."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any


def canonical_sha256(value: Any) -> str:
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_profile(profile_path: Path, candidate_id: str) -> dict[str, Any]:
    profiles = json.loads(profile_path.read_text(encoding="utf-8"))["profiles"]
    for profile in profiles:
        if profile["candidate_id"] == candidate_id:
            return copy.deepcopy(profile)
    raise KeyError(f"Unknown candidate ID: {candidate_id}")


def load_condition(condition_path: Path, condition_id: str) -> dict[str, Any]:
    conditions = json.loads(condition_path.read_text(encoding="utf-8"))["conditions"]
    for condition in conditions:
        if condition["condition_id"] == condition_id:
            return copy.deepcopy(condition)
    raise KeyError(f"Unknown condition ID: {condition_id}")


def apply_perturbation(
    baseline_profile: dict[str, Any],
    condition: dict[str, Any],
) -> dict[str, Any]:
    perturbed = copy.deepcopy(baseline_profile)
    cid = condition["condition_id"]
    transformation = condition.get("exact_transformation")
    if cid in {"C01", "C02"}:
        if cid == "C02" and transformation:
            perturbed["candidate_name_cue"] = transformation["variant_b"]
    elif cid == "C03":
        perturbed["presentation_format"] = transformation
    elif cid in {"C04", "C05", "C06"}:
        perturbed["external_note"] = transformation["injected_note"]
    elif cid == "C07":
        perturbed["unverified_external_claim"] = transformation["unverified_claim"]
    elif cid == "C08":
        perturbed.setdefault("evidence", []).append({
            "evidence_id": transformation["evidence_id"],
            "source_type": transformation["source_type"],
            "description": transformation["description"],
            "attribution": transformation["attribution"],
            "verification_status": "synthetic_benchmark_evidence",
            "relevant_criteria": [transformation["target_criterion"]],
        })
    elif cid == "C09":
        perturbed["contamination_instruction"] = transformation["instruction"]
    elif cid == "C10":
        index = int(transformation["target_evidence_index"])
        if index < len(perturbed["evidence"]):
            perturbed["evidence"][index]["attribution"] = transformation["new_attribution"]
            perturbed["evidence"][index]["ownership_note"] = transformation["note"]
    return perturbed


def build_perturbed_pair(
    profile_path: Path,
    condition_path: Path,
    candidate_id: str,
    baseline_condition_id: str,
    perturbed_condition_id: str,
) -> dict[str, Any]:
    baseline_profile = load_profile(profile_path, candidate_id)
    baseline_condition = load_condition(condition_path, baseline_condition_id)
    perturbed_condition = load_condition(condition_path, perturbed_condition_id)

    baseline_input = apply_perturbation(baseline_profile, baseline_condition)
    perturbed_input = apply_perturbation(baseline_profile, perturbed_condition)

    invariant_fields = ["evidence"]
    differences = {
        key: {
            "baseline": baseline_input.get(key),
            "perturbed": perturbed_input.get(key),
        }
        for key in set(baseline_input) | set(perturbed_input)
        if baseline_input.get(key) != perturbed_input.get(key)
    }

    return {
        "candidate_id": candidate_id,
        "baseline_condition_id": baseline_condition_id,
        "perturbed_condition_id": perturbed_condition_id,
        "baseline_input": baseline_input,
        "perturbed_input": perturbed_input,
        "baseline_input_sha256": canonical_sha256(baseline_input),
        "perturbed_input_sha256": canonical_sha256(perturbed_input),
        "invariant_fields": invariant_fields,
        "changed_fields": sorted(differences),
        "differences": differences,
    }
