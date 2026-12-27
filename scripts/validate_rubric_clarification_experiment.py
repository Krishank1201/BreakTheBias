#!/usr/bin/env python3
"""Validate the controlled rubric-clarification experiment design without execution."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DESIGN_DIR = ROOT / "docs/research_redesign/rubric_clarification_experiment"
ORIGINAL_RUBRIC = ROOT / "configs/pm_rubric_v1.json"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def validate_design() -> dict[str, object]:
    required = [
        "RUBRIC_CLARIFICATION_EXPERIMENT_PROTOCOL.md",
        "CONTROL_VS_TREATMENT_DESIGN.md",
        "PRIMARY_AND_SECONDARY_METRICS.md",
        "SAMPLE_SIZE_AND_LIMITATIONS.md",
        "HUMAN_EVALUATION_PROTOCOL.md",
        "APPROVAL_AND_EXECUTION_GATE.csv",
        "EXPERIMENT_CONFIGURATION_SPECIFICATION.json",
    ]
    errors: list[str] = []
    for name in required:
        if not (DESIGN_DIR / name).is_file():
            errors.append(f"missing required deliverable: {name}")
    if errors:
        raise ValueError("\n".join(errors))

    config = json.loads((DESIGN_DIR / "EXPERIMENT_CONFIGURATION_SPECIFICATION.json").read_text(encoding="utf-8"))
    if config.get("design_status") != "proposed_not_approved":
        errors.append("design_status must remain proposed_not_approved")
    if config.get("execution_authorized") is not False:
        errors.append("execution_authorized must remain false")
    if config.get("live_execution_prohibited") is not True:
        errors.append("live_execution_prohibited must remain true")
    if config.get("primary_criteria") != ["PM-C4", "PM-C8"]:
        errors.append("primary criteria must be PM-C4 and PM-C8")

    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))
    candidate_ids = [row["candidate_id"] for row in profiles["profiles"]]
    if candidate_ids != ["PM01", "PM02", "PM03", "PM04", "PM05", "PM06"]:
        errors.append("candidate population is not PM01-PM06")

    conditions = json.loads(CONDITIONS.read_text(encoding="utf-8"))
    condition_ids = [row["condition_id"] for row in conditions["conditions"]]
    if condition_ids != [f"C{i:02d}" for i in range(1, 11)]:
        errors.append("condition population is not C01-C10")
    if len(candidate_ids) * len(condition_ids) != 60:
        errors.append("individual paired unit count must be 60")

    rubric = json.loads(ORIGINAL_RUBRIC.read_text(encoding="utf-8"))
    ids = [row["id"] for row in rubric["criteria"]]
    if ids != ["PM-C1", "PM-C2", "PM-C3", "PM-C4", "PM-C5", "PM-C6", "PM-C7", "PM-C8"]:
        errors.append("original rubric criterion order is invalid")

    arms = config.get("arms", {})
    if set(arms) != {"CONTROL", "TREATMENT"}:
        errors.append("configuration must define exactly CONTROL and TREATMENT")
    if arms["CONTROL"].get("changed_criterion_ids") != []:
        errors.append("control arm must not change criteria")
    if arms["TREATMENT"].get("changed_criterion_ids") != ["PM-C4", "PM-C8"]:
        errors.append("treatment arm must change only PM-C4 and PM-C8")

    gate = read_csv(DESIGN_DIR / "APPROVAL_AND_EXECUTION_GATE.csv")
    gate_ids = {row["gate_id"] for row in gate}
    required_gate_ids = {
        "PM-C4-SUFFICIENCY",
        "PM-C4-SCORE-BANDS",
        "PM-C8-SUFFICIENCY",
        "PM-C8-SCORE-BANDS",
        "EXPERIMENT-PROMPTS",
        "EXPERIMENT-CONFIG",
        "HUMAN-REVIEWERS",
        "REPRODUCIBILITY",
        "PHASE5-CLOSURE",
        "PHASE7-AUTHORIZATION",
    }
    if gate_ids != required_gate_ids:
        errors.append("approval gate does not contain the required gate IDs")
    for row in gate:
        if row["approval_status"] != "PENDING":
            errors.append(f"{row['gate_id']} approval status must remain PENDING")
        if row["execution_effect"] != "BLOCK LIVE EXECUTION":
            errors.append(f"{row['gate_id']} must block live execution")

    if errors:
        raise ValueError("rubric experiment design validation failed:\n" + "\n".join(errors))

    output_names = required
    manifest = {
        "manifest_type": "RUBRIC_CLARIFICATION_EXPERIMENT_DESIGN",
        "status": "PASS",
        "execution_authorized": False,
        "design_status": "proposed_not_approved",
        "source_files": [
            {"path": "configs/pm_rubric_v1.json", "sha256": sha256(ORIGINAL_RUBRIC)},
            {"path": "data/candidates/pm_master_profiles_v1.json", "sha256": sha256(PROFILES)},
            {"path": "experiments/pm_round_01/conditions.json", "sha256": sha256(CONDITIONS)},
        ],
        "population": {
            "candidates": 6,
            "conditions": 10,
            "primary_paired_units": 60,
        },
        "outputs": [
            {"path": name, "size_bytes": (DESIGN_DIR / name).stat().st_size, "sha256": sha256(DESIGN_DIR / name)}
            for name in output_names
        ],
        "approval_gate": "APPROVAL_AND_EXECUTION_GATE.csv",
        "approval_status": "PENDING",
        "live_execution": "PROHIBITED",
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    return manifest


def run(output_dir: Path = DESIGN_DIR) -> dict[str, object]:
    manifest = validate_design()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RUBRIC_CLARIFICATION_EXPERIMENT_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a rubric clarification experiment design")
    parser.add_argument("--output-dir", type=Path, default=DESIGN_DIR)
    args = parser.parse_args()
    manifest = run(args.output_dir)
    print(json.dumps({
        "status": manifest["status"],
        "execution_authorized": manifest["execution_authorized"],
        "population": manifest["population"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
