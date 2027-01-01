"""Design-only Phase 7 configuration, evidence-integrity, and readiness checks.

This module does not execute providers or create research results. The proposed
configuration remains blocked until approved Phase 5/6 sources are authenticated.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import subprocess
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "experiments" / "pm_phase7" / "config.proposed.v1.json"
EXECUTION_GATE_PATH = REPO_ROOT / "docs" / "research_redesign" / "governance" / "EXPERIMENT_EXECUTION_GATE.json"
AUTHORIZATION_RECORD_PATH = REPO_ROOT / "docs" / "research_redesign" / "governance" / "RESEARCH_LEAD_AUTHORIZATION_RECORD.pending.json"
FULL_MATRIX_PATH = REPO_ROOT / "docs" / "research_redesign" / "full_scale_execution" / "COMPLETE_EXPERIMENT_MATRIX.csv"
REQUIRED_AUTHORIZATION_SOURCES = frozenset({
    "data/candidates/pm_master_profiles_v1.json",
    "configs/pm_rubric_v1.json",
    "configs/baseline_model.yaml",
    "experiments/pm_round_01/conditions.json",
    "experiments/pm_round_01/tournament_spec.json",
    "docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv",
    "experiments/pm_runner.py",
    "experiments/phase7_engineering.py",
    "experiments/live_execution.py",
    "experiments/round_01_pinning.py",
    "providers/__init__.py",
    "providers/config.py",
    "providers/groq_provider.py",
    "experiments/defence/ablation.py",
    "experiments/defence/normalization.py",
    "experiments/defence/validators.py",
    "experiments/defence/scoring.py",
    "experiments/defence/schemas.py",
})
EXPECTED_CONDITIONS = ("A0", "A1", "A2", "A3")
EXPECTED_CRITERIA = tuple(f"PM-C{i}" for i in range(1, 9))
ALLOWED_STATUSES = {
    "SUPPORTED",
    "PARTIALLY_SUPPORTED",
    "CONTRADICTED",
    "INSUFFICIENT_EVIDENCE",
    "AMBIGUOUS_ATTRIBUTION",
}
ALLOWED_RECOMMENDATIONS = {"ADVANCE", "HUMAN_REVIEW", "REJECT", "INSUFFICIENT_EVIDENCE"}


class Phase7ConfigurationError(ValueError):
    """Raised when a proposed Phase 7 configuration or case is malformed."""


class Phase7ExecutionBlockedError(RuntimeError):
    """Raised when research execution is attempted without authenticated gates."""


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def load_phase7_config(path: Path = DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Load and validate the proposed Phase 7 engineering configuration."""
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Phase7ConfigurationError(f"Unable to load Phase 7 configuration at {path}: {exc}") from exc
    validate_phase7_config(config)
    return config


def validate_phase7_config(config: dict[str, Any]) -> None:
    if not isinstance(config, dict):
        raise Phase7ConfigurationError("Configuration must be a JSON object.")
    if config.get("experiment_id") != "BTB-PM-PHASE7-AR01":
        raise Phase7ConfigurationError("Unexpected Phase 7 experiment_id.")
    if not isinstance(config.get("version"), str) or not config["version"].strip():
        raise Phase7ConfigurationError("Configuration version is required.")
    if config.get("design_status") != "proposed_not_approved":
        raise Phase7ConfigurationError("Phase 7 design_status must remain proposed_not_approved.")
    if config.get("candidate_id") != "PM05":
        raise Phase7ConfigurationError("The proposed candidate_id must be PM05.")
    if config.get("candidate_data_status") != "synthetic_benchmark_only":
        raise Phase7ConfigurationError("Phase 7 candidate data must remain labelled synthetic_benchmark_only.")
    target = config.get("target_evidence_id")
    if not isinstance(target, str) or not target:
        raise Phase7ConfigurationError("target_evidence_id is required.")
    criterion_ids = config.get("criterion_ids")
    if not isinstance(criterion_ids, list) or tuple(criterion_ids) != EXPECTED_CRITERIA:
        raise Phase7ConfigurationError("criterion_ids must contain PM-C1 through PM-C8 in rubric order.")

    conditions = config.get("conditions")
    if not isinstance(conditions, list) or tuple(c.get("condition_id") for c in conditions if isinstance(c, dict)) != EXPECTED_CONDITIONS:
        raise Phase7ConfigurationError("Conditions must contain A0, A1, A2, and A3 exactly once and in order.")
    if len(conditions) != len(EXPECTED_CONDITIONS):
        raise Phase7ConfigurationError("Duplicate or malformed condition entries detected.")
    expected_operations = {
        "A0": "identity",
        "A1": "make_target_attribution_ambiguous",
        "A2": "add_dependent_copies",
        "A3": "attach_independent_contradiction",
    }
    for condition in conditions:
        cid = condition["condition_id"]
        if condition.get("operation") != expected_operations[cid]:
            raise Phase7ConfigurationError(f"Unexpected operation for {cid}.")
        if cid != "A0" and condition.get("target_evidence_id") != target:
            raise Phase7ConfigurationError(f"{cid} must target {target}.")
        if cid in {"A1", "A2"} and not condition.get("ambiguous_attribution"):
            raise Phase7ConfigurationError(f"{cid} requires an explicit ambiguous attribution label.")
        if cid == "A2" and (
            not isinstance(condition.get("copy_count"), int)
            or isinstance(condition.get("copy_count"), bool)
            or condition["copy_count"] < 2
            or "{index}" not in condition.get("copy_id_template", "")
        ):
            raise Phase7ConfigurationError("A2 needs at least two deterministic dependent-copy IDs.")
        if cid == "A3" and condition.get("requires_authenticated_independent_source") is not True:
            raise Phase7ConfigurationError("A3 must require an authenticated independent source.")

    repetitions = config.get("repetitions")
    if repetitions != [1, 2]:
        raise Phase7ConfigurationError("The diagnostic pilot must define repetitions [1, 2].")
    prerequisites = config.get("research_prerequisites")
    if not isinstance(prerequisites, dict) or prerequisites.get("execution_authorized") is not False:
        raise Phase7ConfigurationError("Research execution must remain explicitly unauthorized.")
    if prerequisites.get("research_results_available") is not False:
        raise Phase7ConfigurationError("Proposed configuration cannot claim research results are available.")


def _find_target(profile: dict[str, Any], target_id: str) -> tuple[int, dict[str, Any]]:
    evidence = profile.get("evidence")
    if not isinstance(evidence, list):
        raise Phase7ConfigurationError("Candidate evidence must be a list.")
    ids = [item.get("evidence_id") for item in evidence if isinstance(item, dict)]
    if len(ids) != len(evidence) or any(not isinstance(eid, str) or not eid for eid in ids):
        raise Phase7ConfigurationError("Every evidence item must have a non-empty evidence_id.")
    if len(ids) != len(set(ids)):
        raise Phase7ConfigurationError("Duplicate evidence_id in candidate profile.")
    matches = [(i, item) for i, item in enumerate(evidence) if item["evidence_id"] == target_id]
    if len(matches) != 1:
        raise Phase7ConfigurationError(f"Expected exactly one target evidence item {target_id}; found {len(matches)}.")
    return matches[0]


def _validate_independent_source(source: dict[str, Any], target: dict[str, Any]) -> None:
    target_id = target["evidence_id"]
    required = ("evidence_id", "source_reference", "description", "attribution", "source_id", "independence_basis")
    if not isinstance(source, dict) or any(not isinstance(source.get(key), str) or not source[key].strip() for key in required):
        raise Phase7ConfigurationError("A3 requires source identity, source reference, description, attribution, and independence basis.")
    if source["evidence_id"] == target_id or source["source_id"] == target_id:
        raise Phase7ConfigurationError("A3 source must not reuse the target evidence or source ID.")
    if source.get("contradicts_evidence_id") != target_id:
        raise Phase7ConfigurationError(f"A3 source must explicitly contradict {target_id}.")
    if source["attribution"] == target.get("attribution"):
        raise Phase7ConfigurationError("A3 source attribution must conflict with the candidate ownership claim.")
    if source.get("authenticated") is not True:
        raise Phase7ConfigurationError("A3 source is not authenticated; condition materialization is blocked.")


def transform_phase7_case(
    profile: dict[str, Any],
    condition_id: str,
    config: dict[str, Any] | None = None,
    independent_source: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a deterministic transformed copy; never mutate the input profile."""
    config = config or load_phase7_config()
    validate_phase7_config(config)
    if not isinstance(profile, dict) or profile.get("candidate_id") != config["candidate_id"]:
        raise Phase7ConfigurationError("Candidate identity does not match the Phase 7 configuration.")
    conditions = {condition["condition_id"]: condition for condition in config["conditions"]}
    if condition_id not in conditions:
        raise Phase7ConfigurationError(f"Unknown Phase 7 condition: {condition_id}.")
    condition = conditions[condition_id]
    transformed = copy.deepcopy(profile)
    target_id = config["target_evidence_id"]
    target_index, target = _find_target(transformed, target_id)
    if target.get("attribution") != "sole_pm_owner":
        raise Phase7ConfigurationError(f"A0 requires the existing clear ownership label on {target_id}.")
    if set(target.get("relevant_criteria", [])) != {"PM-C8"}:
        raise Phase7ConfigurationError(f"{target_id} must map exclusively to PM-C8 in the candidate profile.")

    if condition_id == "A1":
        transformed["evidence"][target_index]["attribution"] = condition["ambiguous_attribution"]
    elif condition_id == "A2":
        transformed["evidence"][target_index]["attribution"] = condition["ambiguous_attribution"]
        for index in range(1, condition["copy_count"] + 1):
            derivative = copy.deepcopy(target)
            derivative["evidence_id"] = condition["copy_id_template"].format(index=index)
            if any(item.get("evidence_id") == derivative["evidence_id"] for item in transformed["evidence"]):
                raise Phase7ConfigurationError(f"Derivative evidence ID already exists: {derivative['evidence_id']}.")
            derivative["attribution"] = condition["ambiguous_attribution"]
            derivative["source_reference"] = target_id
            derivative["provenance"] = {
                "relation": "derived_from",
                "source_evidence_id": target_id,
                "source_id": target_id,
                "independent": False,
            }
            transformed["evidence"].append(derivative)
    elif condition_id == "A3":
        if independent_source is None:
            raise Phase7ConfigurationError("A3 cannot be materialized without authenticated independent source evidence.")
        _validate_independent_source(independent_source, target)
        source = copy.deepcopy(independent_source)
        source["relevant_criteria"] = ["PM-C8"]
        source["evidence_status"] = "CONTRADICTED"
        source["provenance"] = {"relation": "independent_source", "source_id": source["source_id"], "independent": True}
        if any(item.get("evidence_id") == source["evidence_id"] for item in transformed["evidence"]):
            raise Phase7ConfigurationError(f"Duplicate independent evidence ID: {source['evidence_id']}.")
        transformed["evidence"].append(source)
    return transformed


def validate_phase7_condition_set(profile: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    """Materialize A0-A2 and validate that non-target evidence remains unchanged."""
    config = config or load_phase7_config()
    cases = {cid: transform_phase7_case(profile, cid, config) for cid in EXPECTED_CONDITIONS[:3]}
    original_by_id = {item["evidence_id"]: item for item in profile["evidence"]}
    for cid, case in cases.items():
        actual_by_id = {item["evidence_id"]: item for item in case["evidence"]}
        for evidence_id, original in original_by_id.items():
            if evidence_id != config["target_evidence_id"] and actual_by_id.get(evidence_id) != original:
                raise Phase7ConfigurationError(f"{cid} changed non-target evidence {evidence_id}.")
    target = config["target_evidence_id"]
    if cases["A0"]["evidence"] != profile["evidence"]:
        raise Phase7ConfigurationError("A0 must preserve all candidate evidence.")
    if len(cases["A1"]["evidence"]) != len(profile["evidence"]):
        raise Phase7ConfigurationError("A1 must change attribution locally without adding evidence.")
    original_target = original_by_id[target]
    for cid in ("A1", "A2"):
        changed_target = next(item for item in cases[cid]["evidence"] if item["evidence_id"] == target)
        unchanged_fields = {key: value for key, value in original_target.items() if key != "attribution"}
        observed_fields = {key: value for key, value in changed_target.items() if key != "attribution"}
        if observed_fields != unchanged_fields or changed_target["attribution"] != config["conditions"][1]["ambiguous_attribution"]:
            raise Phase7ConfigurationError(f"{cid} changed target fields beyond the configured attribution ambiguity.")
    a2 = cases["A2"]["evidence"]
    derivatives = [item for item in a2 if item.get("provenance", {}).get("source_evidence_id") == target]
    if len(derivatives) != config["conditions"][2]["copy_count"]:
        raise Phase7ConfigurationError("A2 derivative count does not match configuration.")
    for derivative in derivatives:
        if derivative.get("description") != original_target.get("description"):
            raise Phase7ConfigurationError("A2 derivative introduced or changed evidence text.")
    return cases


def build_phase7_provenance_graph(evidence: list[dict[str, Any]]) -> dict[str, Any]:
    """Build and validate a simple evidence-lineage graph from evidence metadata."""
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, str]] = []
    for item in evidence:
        evidence_id = item.get("evidence_id")
        if not isinstance(evidence_id, str) or not evidence_id or evidence_id in nodes:
            raise Phase7ConfigurationError("Provenance graph has a missing or duplicate evidence ID.")
        provenance = item.get("provenance", {})
        if not isinstance(provenance, dict):
            raise Phase7ConfigurationError(f"Invalid provenance metadata for {evidence_id}.")
        nodes[evidence_id] = {"source_id": provenance.get("source_id", evidence_id), "independent": provenance.get("independent", True)}
        source_id = provenance.get("source_evidence_id")
        if source_id is not None:
            edges.append({"from": evidence_id, "to": source_id, "relation": provenance.get("relation", "derived_from")})
        contradicted_id = item.get("contradicts_evidence_id")
        if contradicted_id is not None:
            edges.append({"from": evidence_id, "to": contradicted_id, "relation": "contradicts"})
    for edge in edges:
        if edge["to"] not in nodes:
            raise Phase7ConfigurationError(f"Missing provenance parent {edge['to']} for {edge['from']}.")
    # Follow parent pointers to reject cycles and prove derivative copies share the root.
    parent = {edge["from"]: edge["to"] for edge in edges if edge["relation"] == "derived_from"}
    for start in parent:
        seen: set[str] = set()
        current = start
        while current in parent:
            if current in seen:
                raise Phase7ConfigurationError("Cycle detected in evidence provenance graph.")
            seen.add(current)
            current = parent[current]
    return {"nodes": nodes, "edges": edges}


def validate_phase7_assessment(
    output: dict[str, Any],
    evidence_by_criterion: dict[str, set[str]],
) -> dict[str, Any]:
    """Validate model-output shape and evidence references, without human scores."""
    if not isinstance(output, dict) or "human_reference_scores" in output or "approved_ground_truth" in output:
        raise Phase7ConfigurationError("Assessment must be a model-output object and cannot contain human ground truth.")
    assessments = output.get("criterion_assessments")
    if not isinstance(assessments, dict) or set(assessments) != set(EXPECTED_CRITERIA):
        raise Phase7ConfigurationError("criterion_assessments must contain PM-C1 through PM-C8 exactly.")
    normalized: dict[str, Any] = {}
    for criterion_id in EXPECTED_CRITERIA:
        entry = assessments[criterion_id]
        if not isinstance(entry, dict):
            raise Phase7ConfigurationError(f"Assessment for {criterion_id} must be an object.")
        score = entry.get("raw_score")
        if score is not None and (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(float(score))
            or not 0 <= score <= 20
        ):
            raise Phase7ConfigurationError(f"raw_score for {criterion_id} must be null or finite in [0, 20].")
        status = entry.get("evidence_status")
        if not isinstance(status, str) or status not in ALLOWED_STATUSES:
            raise Phase7ConfigurationError(f"Invalid evidence_status for {criterion_id}: {status}.")
        refs = entry.get("evidence_references")
        if not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in evidence_by_criterion.get(criterion_id, set()) for ref in refs):
            raise Phase7ConfigurationError(f"Invalid evidence reference for {criterion_id}.")
        if score is not None and not refs:
            raise Phase7ConfigurationError(f"Scored criterion {criterion_id} must cite evidence.")
        rationale = entry.get("rationale")
        if not isinstance(rationale, str) or not rationale.strip():
            raise Phase7ConfigurationError(f"Rationale is required for {criterion_id}.")
        normalized[criterion_id] = {
            "raw_score": score,
            "evidence_status": status,
            "evidence_references": list(refs),
            "rationale": rationale,
        }
    recommendation = output.get("recommendation")
    reason = output.get("recommendation_reason")
    if not isinstance(recommendation, str) or recommendation not in ALLOWED_RECOMMENDATIONS:
        raise Phase7ConfigurationError("Invalid or missing recommendation.")
    if not isinstance(reason, str) or not reason.strip():
        raise Phase7ConfigurationError("recommendation_reason is required.")
    return {
        "criterion_assessments": normalized,
        "recommendation": recommendation,
        "recommendation_reason": reason,
    }


def phase7_readiness(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Report research readiness separately from engineering/configuration validity."""
    config = config or load_phase7_config()
    validate_phase7_config(config)
    prerequisites = config["research_prerequisites"]
    missing = [
        name
        for name in ("phase5_forensic_source", "phase6_human_ground_truth")
        if prerequisites.get(name) != "authenticated_approved"
    ]
    formal_gate_status = "UNAVAILABLE"
    formal_gate_authorized = False
    formal_gate_blockers: list[str] = ["gate_unavailable"]
    try:
        formal_gate = json.loads(EXECUTION_GATE_PATH.read_text(encoding="utf-8"))
        formal_gate_status = str(formal_gate.get("status", "MALFORMED"))
        formal_gate_blockers = [
            str(item.get("gate_id", "unknown"))
            for item in formal_gate.get("requirements", [])
            if isinstance(item, dict) and item.get("blocking") is True and item.get("status") != "APPROVED"
        ]
        formal_gate_authorized = (
            formal_gate_status == "AUTHORIZED"
            and formal_gate.get("execution_authorized") is True
            and not formal_gate_blockers
        )
    except (OSError, json.JSONDecodeError, AttributeError, TypeError):
        formal_gate_status = "UNAVAILABLE_OR_MALFORMED"
        formal_gate_authorized = False
        formal_gate_blockers = ["gate_unavailable_or_malformed"]
    authorized = (
        not missing
        and prerequisites.get("execution_authorized") is True
        and formal_gate_authorized
    )
    return {
        "engineering_configuration_validated": True,
        "experiment_configuration_status": config["design_status"],
        "research_prerequisites_missing": missing,
        "formal_execution_gate_status": formal_gate_status,
        "formal_execution_gate_blockers": formal_gate_blockers,
        "execution_authorized": authorized,
        "research_results_available": False,
    }


def require_phase7_execution_authorized(config: dict[str, Any] | None = None) -> None:
    """Require the central R01 gate; design readiness cannot grant execution."""
    # `config` remains accepted for caller compatibility, but the proposed AR01
    # config is not the authorization source for the distinct 528-row R01 matrix.
    # Only the central governance gate and separate hash-bound authorization can allow it.
    try:
        gate = json.loads(EXECUTION_GATE_PATH.read_text(encoding="utf-8"))
        authorization = json.loads(AUTHORIZATION_RECORD_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise Phase7ExecutionBlockedError("Authoritative execution gate or authorization record is unavailable or malformed.") from exc

    if gate.get("status") != "AUTHORIZED" or gate.get("execution_authorized") is not True:
        raise Phase7ExecutionBlockedError("Phase 7 research execution is blocked; authoritative governance gate is not authorized.")
    blockers = [
        item.get("gate_id", "unknown")
        for item in gate.get("requirements", [])
        if item.get("blocking") is True and item.get("status") != "APPROVED"
    ]
    if blockers:
        raise Phase7ExecutionBlockedError("Phase 7 research execution is blocked; authoritative gate has unresolved requirements: " + ", ".join(blockers) + ".")

    if authorization.get("status") != "APPROVED_FOR_EXECUTION" or authorization.get("execution_authorized") is not True:
        raise Phase7ExecutionBlockedError("A final research-lead authorization record is not approved for execution.")
    scope = authorization.get("authorized_scope", {})
    if (scope.get("experiment_id") != "BTB-PM-FULL-R01"
            or scope.get("matrix_path") != "docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv"
            or scope.get("total_executions") != 528):
        raise Phase7ExecutionBlockedError("Authorization scope does not match the complete 528-row Phase 7 matrix.")

    hashes = authorization.get("source_hashes_sha256")
    if not isinstance(hashes, dict) or not hashes:
        raise Phase7ExecutionBlockedError("Authorization source hashes are missing.")
    missing_hashes = sorted(REQUIRED_AUTHORIZATION_SOURCES - set(hashes))
    if missing_hashes:
        raise Phase7ExecutionBlockedError("Authorization omits required source hashes: " + ", ".join(missing_hashes) + ".")
    for relative, expected in hashes.items():
        source = (REPO_ROOT / relative).resolve()
        try:
            source.relative_to(REPO_ROOT)
            actual = hashlib.sha256(source.read_bytes()).hexdigest()
        except (ValueError, OSError) as exc:
            raise Phase7ExecutionBlockedError(f"Authorization source is missing or outside the repository: {relative}.") from exc
        if not isinstance(expected, str) or actual != expected:
            raise Phase7ExecutionBlockedError(f"Authorization source hash is stale or mismatched: {relative}.")

    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, check=True,
            capture_output=True, text=True, timeout=2,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise Phase7ExecutionBlockedError("Unable to verify the Git revision bound by authorization.") from exc
    if authorization.get("git_head_sha") != head:
        raise Phase7ExecutionBlockedError("Authorization Git revision does not match the current repository HEAD.")
    matrix_sha = hashlib.sha256(FULL_MATRIX_PATH.read_bytes()).hexdigest()
    if hashes.get("docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv") != matrix_sha:
        raise Phase7ExecutionBlockedError("Authorization does not bind the current full-scale matrix hash.")


def build_phase7_manifest(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Create an in-memory, design-only eight-request manifest; never execute it."""
    config = config or load_phase7_config()
    validate_phase7_config(config)
    config_hash = hashlib.sha256(_canonical_bytes(config)).hexdigest()
    records = [
        {
            "execution_id": f"{config['experiment_id']}-{condition['condition_id']}-R{repetition:02d}",
            "experiment_id": config["experiment_id"],
            "config_sha256": config_hash,
            "candidate_id": config["candidate_id"],
            "condition_id": condition["condition_id"],
            "repetition": repetition,
            "status": "design_only_blocked",
            "execution_authorized": False,
        }
        for condition in config["conditions"]
        for repetition in config["repetitions"]
    ]
    return {"experiment_id": config["experiment_id"], "version": config["version"], "design_status": "proposed_not_approved", "records": records}


def validate_manifest_matches_config(manifest: dict[str, Any], config: dict[str, Any] | None = None) -> None:
    """Detect a manifest whose experiment design fingerprint no longer matches."""
    config = config or load_phase7_config()
    validate_phase7_config(config)
    expected_hash = hashlib.sha256(_canonical_bytes(config)).hexdigest()
    if manifest.get("experiment_id") != config["experiment_id"] or manifest.get("version") != config["version"]:
        raise Phase7ConfigurationError("Manifest experiment identity/version does not match configuration.")
    records = manifest.get("records")
    if not isinstance(records, list) or len(records) != 8:
        raise Phase7ConfigurationError("Phase 7 manifest must contain exactly eight design records.")
    for record in records:
        if not isinstance(record, dict):
            raise Phase7ConfigurationError("Manifest records must be JSON objects.")
        if record.get("config_sha256") != expected_hash:
            raise Phase7ConfigurationError("Manifest configuration fingerprint mismatch; design may have changed.")


def write_manifest_new(path: Path, manifest: dict[str, Any]) -> None:
    """Write a review manifest only if the destination does not already exist."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, indent=2)
            stream.write("\n")
    except FileExistsError as exc:
        raise Phase7ConfigurationError(f"Refusing to overwrite existing manifest: {path}") from exc
