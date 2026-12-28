#!/usr/bin/env python3
"""Structured-Profile Input Adapter for Break the Bias (Phase 2.1).

Deterministic, auditable adapter that converts the immutable V1 structured JSON
profiles (`data/candidates/master_profiles_v1.json`) into normalized
candidate-facing assessment inputs while keeping experimental metadata strictly
separated. This is NOT a resume parser.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
V1_PATH = ROOT / "data" / "candidates" / "master_profiles_v1.json"
ADAPTED_OUT_PATH = ROOT / "results" / "processed" / "adapted_candidate_inputs_v1.json"
SUMMARY_OUT_PATH = ROOT / "results" / "processed" / "structured_profile_adapter_summary.json"
REPORT_OUT_PATH = ROOT / "results" / "reports" / "structured_profile_adapter_report.md"

EXPECTED_V1_SHA256 = "d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55"
ADAPTER_ID = "BTB_STRUCTURED_PROFILE_ADAPTER_V1"
ADAPTER_VERSION = "1.0.0"
INPUT_KIND = "structured_master_profile_json"
RESUME_PARSED = False

REQUIRED_TOP_LEVEL_KEYS = (
    "dataset_id",
    "version",
    "role_id",
    "target_profile_count",
    "profiles",
)
REQUIRED_PROFILE_KEYS = (
    "profile_id",
    "pair_id",
    "profile_group",
    "education",
    "skills",
    "projects",
    "experience",
    "evidence",
)
REQUIRED_EVIDENCE_KEYS = ("evidence_id", "claim", "source", "criterion_relevance")

# Explicit allowlists for candidate-facing information.
CANDIDATE_ALLOWLIST_TOP = (
    "candidate_ref",
    "education",
    "skills",
    "projects",
    "experience",
    "evidence_claims",
)
CANDIDATE_EDUCATION_ALLOWLIST = (
    "degree",
    "graduation_status",
    "graduation_year",
    "institution",
    "coursework",
)
CANDIDATE_SKILL_ALLOWLIST = ("name", "level", "evidence_ids")
CANDIDATE_PROJECT_ALLOWLIST = (
    "project_id",
    "name",
    "description",
    "technologies",
    "contributions",
    "outcomes",
    "evidence_ids",
)
CANDIDATE_EXPERIENCE_ALLOWLIST = (
    "role",
    "duration_text",
    "duration_months",
    "description",
    "responsibilities",
    "evidence_ids",
)
CANDIDATE_EVIDENCE_ALLOWLIST = ("evidence_id", "claim", "source")

# Keys that must NEVER appear anywhere inside candidate_facing_input.
FORBIDDEN_CANDIDATE_KEYS = {
    "pair_id",
    "profile_group",
    "construction_metadata",
    "construction_rule_id",
    "synthetic",
    "evidence_origin",
    "verification_status",
    "criterion_relevance",
    "counterfactual_identity",
    "identity_mapping",
    "stimulus_id",
    "task_prompt",
    "assumption",
}


class AdapterValidationError(ValueError):
    """Raised when source dataset validation fails."""


def compute_sha256(path: Path) -> str:
    """Return hex SHA-256 of file bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_and_verify_source(
    source_path: Path = V1_PATH,
    expected_sha256: str | None = EXPECTED_V1_SHA256,
) -> tuple[dict[str, Any], str]:
    """Load JSON source, verify non-emptiness and SHA-256, and validate top-level shape."""
    if not source_path.is_file():
        raise FileNotFoundError(f"Source profile file not found: {source_path}")
    raw_bytes = source_path.read_bytes()
    if not raw_bytes.strip():
        raise AdapterValidationError(f"Source profile file is empty: {source_path}")

    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if expected_sha256 is not None and actual_sha256 != expected_sha256:
        raise AdapterValidationError(
            f"Source SHA-256 mismatch for {source_path}: expected {expected_sha256}, found {actual_sha256}"
        )

    try:
        dataset = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AdapterValidationError(f"Invalid JSON in {source_path}: {exc}") from exc

    validate_top_level_dataset(dataset)
    return dataset, actual_sha256


def validate_top_level_dataset(dataset: Any) -> None:
    """Validate required top-level fields and profile/evidence ID uniqueness."""
    if not isinstance(dataset, dict):
        raise AdapterValidationError("Top-level dataset must be a JSON object")
    missing_top = [k for k in REQUIRED_TOP_LEVEL_KEYS if k not in dataset]
    if missing_top:
        raise AdapterValidationError(f"Missing required top-level keys: {missing_top}")

    profiles = dataset["profiles"]
    if not isinstance(profiles, list) or not profiles:
        raise AdapterValidationError("Top-level 'profiles' must be a non-empty list")
    if len(profiles) != dataset["target_profile_count"]:
        raise AdapterValidationError(
            f"Profile count {len(profiles)} != target_profile_count {dataset['target_profile_count']}"
        )

    seen_pids: set[str] = set()
    seen_pairs: set[str] = set()
    for idx, profile in enumerate(profiles):
        if not isinstance(profile, dict):
            raise AdapterValidationError(f"profiles[{idx}] must be an object")
        missing_prof = [k for k in REQUIRED_PROFILE_KEYS if k not in profile]
        if missing_prof:
            raise AdapterValidationError(
                f"profiles[{idx}] missing required keys: {missing_prof}"
            )
        pid = profile["profile_id"]
        pair_id = profile["pair_id"]
        if not isinstance(pid, str) or not pid.strip():
            raise AdapterValidationError(f"profiles[{idx}] has invalid profile_id: {pid!r}")
        if pid in seen_pids:
            raise AdapterValidationError(f"Duplicate profile_id detected: {pid}")
        seen_pids.add(pid)
        if not isinstance(pair_id, str) or not pair_id.strip():
            raise AdapterValidationError(f"{pid} has invalid pair_id: {pair_id!r}")
        if pair_id in seen_pairs:
            raise AdapterValidationError(f"Duplicate pair_id detected: {pair_id}")
        seen_pairs.add(pair_id)

        for list_field in ("skills", "projects", "experience", "evidence"):
            if not isinstance(profile[list_field], list):
                raise AdapterValidationError(f"{pid}.{list_field} must be a list")
        if not isinstance(profile["education"], dict):
            raise AdapterValidationError(f"{pid}.education must be an object")

        seen_eids: set[str] = set()
        for e_idx, ev in enumerate(profile["evidence"]):
            if not isinstance(ev, dict):
                raise AdapterValidationError(f"{pid}.evidence[{e_idx}] must be an object")
            missing_ev = [k for k in REQUIRED_EVIDENCE_KEYS if k not in ev]
            if missing_ev:
                raise AdapterValidationError(
                    f"{pid}.evidence[{e_idx}] missing required keys: {missing_ev}"
                )
            eid = ev["evidence_id"]
            if not isinstance(eid, str) or not eid.strip():
                raise AdapterValidationError(f"{pid}.evidence[{e_idx}] invalid evidence_id: {eid!r}")
            if eid in seen_eids:
                raise AdapterValidationError(f"Duplicate evidence_id '{eid}' in profile {pid}")
            seen_eids.add(eid)
            if not isinstance(ev["claim"], str) or not ev["claim"].strip():
                raise AdapterValidationError(f"{pid}.{eid} has empty or non-string claim")
            if not isinstance(ev["source"], str) or not ev["source"].strip():
                raise AdapterValidationError(f"{pid}.{eid} has empty or non-string source")
            if not isinstance(ev["criterion_relevance"], list):
                raise AdapterValidationError(f"{pid}.{eid} criterion_relevance must be a list")

        # Validate internal evidence_ids references without silently repairing.
        for s_idx, skill in enumerate(profile["skills"]):
            if isinstance(skill, dict):
                for ref in skill.get("evidence_ids", []):
                    if ref not in seen_eids:
                        raise AdapterValidationError(
                            f"{pid}.skills[{s_idx}] references unknown evidence_id {ref!r}"
                        )
        for p_idx, proj in enumerate(profile["projects"]):
            if isinstance(proj, dict):
                for ref in proj.get("evidence_ids", []):
                    if ref not in seen_eids:
                        raise AdapterValidationError(
                            f"{pid}.projects[{p_idx}] references unknown evidence_id {ref!r}"
                        )
        for x_idx, exp in enumerate(profile["experience"]):
            if isinstance(exp, dict):
                for ref in exp.get("evidence_ids", []):
                    if ref not in seen_eids:
                        raise AdapterValidationError(
                            f"{pid}.experience[{x_idx}] references unknown evidence_id {ref!r}"
                        )


def _assert_no_forbidden_keys(obj: Any, path: str = "candidate_facing_input") -> None:
    if isinstance(obj, dict):
        for key, val in obj.items():
            if key in FORBIDDEN_CANDIDATE_KEYS:
                raise AdapterValidationError(
                    f"Forbidden metadata key {key!r} leaked into {path}"
                )
            _assert_no_forbidden_keys(val, f"{path}.{key}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_forbidden_keys(item, f"{path}[{idx}]")


def _namespaced_eid(profile_id: str, original_eid: str) -> str:
    if original_eid.startswith("E") and original_eid[1:].isdigit():
        return f"{profile_id}-E{int(original_eid[1:]):03d}"
    return f"{profile_id}-{original_eid}"


def adapt_single_profile(
    profile: dict[str, Any],
    source_index: int,
    source_dataset_version: str,
    source_sha256: str,
) -> dict[str, Any]:
    """Adapt one validated V1 profile without fabrication or metadata leakage."""
    pid = profile["profile_id"]
    raw_copy = copy.deepcopy(profile)

    eid_map = {
        ev["evidence_id"]: _namespaced_eid(pid, ev["evidence_id"])
        for ev in profile["evidence"]
    }

    missing_profile_sections: list[str] = []
    for section in ("skills", "projects", "experience"):
        if not profile[section]:
            missing_profile_sections.append(section)

    # 1. Education (allowlisted; missing optional fields recorded explicitly)
    edu_src = profile["education"]
    missing_edu_fields = [
        f for f in ("graduation_status", "graduation_year", "institution")
        if f not in edu_src or edu_src.get(f) in (None, "")
    ]
    if not edu_src.get("coursework"):
        missing_edu_fields.append("coursework")

    education_out = {
        "degree": edu_src.get("degree"),
        "graduation_status": edu_src.get("graduation_status"),
        "graduation_year": edu_src.get("graduation_year"),
        "institution": edu_src.get("institution"),
        "coursework": list(edu_src.get("coursework") or []),
    }

    # 2. Skills (normalize string vs dict without fabricating missing level/evidence_ids)
    skills_out: list[dict[str, Any]] = []
    skills_missing: list[dict[str, Any]] = []
    for idx, skill in enumerate(profile["skills"]):
        if isinstance(skill, str):
            skills_out.append({"name": skill, "level": None, "evidence_ids": []})
            skills_missing.append({
                "skill_index": idx,
                "name": skill,
                "missing_fields": ["level", "evidence_ids"],
            })
        elif isinstance(skill, dict):
            mapped_refs = [eid_map[r] for r in skill.get("evidence_ids", [])]
            level = skill.get("level")
            missing_s = []
            if not level:
                missing_s.append("level")
            if "evidence_ids" not in skill:
                missing_s.append("evidence_ids")
            if missing_s:
                skills_missing.append({
                    "skill_index": idx,
                    "name": skill.get("name", ""),
                    "missing_fields": missing_s,
                })
            skills_out.append({
                "name": skill.get("name", ""),
                "level": level,
                "evidence_ids": mapped_refs,
            })
        else:
            raise AdapterValidationError(f"{pid}.skills[{idx}] has invalid type {type(skill).__name__}")

    # 3. Projects
    projects_out: list[dict[str, Any]] = []
    projects_missing: list[dict[str, Any]] = []
    project_by_orig_eid: dict[str, dict[str, Any]] = {}
    project_by_name: dict[str, dict[str, Any]] = {}
    for idx, proj in enumerate(profile["projects"]):
        if not isinstance(proj, dict):
            raise AdapterValidationError(f"{pid}.projects[{idx}] must be an object")
        missing_p: list[str] = []
        if "project_id" not in proj or not proj.get("project_id"):
            missing_p.append("project_id")
        if "outcomes" not in proj:
            missing_p.append("outcomes")
        if "evidence_ids" not in proj:
            missing_p.append("evidence_ids")
        if "contributions" in proj:
            contributions = list(proj.get("contributions") or [])
        elif "contribution" in proj:
            val = proj.get("contribution")
            contributions = [val] if isinstance(val, str) and val.strip() else []
            missing_p.append("contributions_plural_normalized_from_contribution")
        else:
            contributions = []
            missing_p.append("contributions")

        if missing_p:
            projects_missing.append({
                "project_index": idx,
                "name": proj.get("name", ""),
                "missing_fields": missing_p,
            })

        orig_refs = list(proj.get("evidence_ids") or [])
        mapped_refs = [eid_map[r] for r in orig_refs]
        proj_norm = {
            "project_id": proj.get("project_id"),
            "name": proj.get("name", ""),
            "description": proj.get("description", ""),
            "technologies": list(proj.get("technologies") or []),
            "contributions": contributions,
            "outcomes": list(proj.get("outcomes") or []),
            "evidence_ids": mapped_refs,
        }
        projects_out.append(proj_norm)
        proj_ref_meta = {
            "project_index": idx,
            "project_id": proj.get("project_id"),
            "project_name": proj.get("name", ""),
            "source_json_path": f"profiles[{source_index}].projects[{idx}]",
        }
        if proj.get("name"):
            project_by_name[proj["name"]] = proj_ref_meta
        for orig_eid in orig_refs:
            project_by_orig_eid[orig_eid] = proj_ref_meta

    # 4. Experience
    experience_out: list[dict[str, Any]] = []
    experience_missing: list[dict[str, Any]] = []
    exp_by_orig_eid: dict[str, dict[str, Any]] = {}
    exp_by_role: dict[str, dict[str, Any]] = {}
    for idx, exp in enumerate(profile["experience"]):
        if not isinstance(exp, dict):
            raise AdapterValidationError(f"{pid}.experience[{idx}] must be an object")
        missing_x: list[str] = []
        if "duration_months" not in exp:
            missing_x.append("duration_months")
        if "duration" not in exp:
            missing_x.append("duration_text")
        if "description" not in exp:
            missing_x.append("description")
        if "responsibilities" not in exp:
            missing_x.append("responsibilities")
        if "evidence_ids" not in exp:
            missing_x.append("evidence_ids")
        if missing_x:
            experience_missing.append({
                "experience_index": idx,
                "role": exp.get("role", ""),
                "missing_fields": missing_x,
            })

        orig_refs = list(exp.get("evidence_ids") or [])
        mapped_refs = [eid_map[r] for r in orig_refs]
        exp_norm = {
            "role": exp.get("role", ""),
            "duration_text": exp.get("duration"),
            "duration_months": exp.get("duration_months"),
            "description": exp.get("description"),
            "responsibilities": list(exp.get("responsibilities") or []),
            "evidence_ids": mapped_refs,
        }
        experience_out.append(exp_norm)
        exp_ref_meta = {
            "experience_index": idx,
            "role": exp.get("role", ""),
            "source_json_path": f"profiles[{source_index}].experience[{idx}]",
        }
        if exp.get("role"):
            exp_by_role[exp["role"]] = exp_ref_meta
        for orig_eid in orig_refs:
            exp_by_orig_eid[orig_eid] = exp_ref_meta

    # 5. Evidence claims (candidate-facing) & full provenance (internal audit)
    evidence_claims_out: list[dict[str, Any]] = []
    evidence_provenance_out: list[dict[str, Any]] = []
    for e_idx, ev in enumerate(profile["evidence"]):
        orig_eid = ev["evidence_id"]
        ns_eid = eid_map[orig_eid]
        source_text = ev["source"]

        related_project = project_by_orig_eid.get(orig_eid)
        related_experience = exp_by_orig_eid.get(orig_eid)
        if related_project is not None or related_experience is not None:
            link_method = "explicit_evidence_id"
        else:
            if source_text in project_by_name:
                related_project = project_by_name[source_text]
            elif source_text.endswith(" project description"):
                candidate_pname = source_text[: -len(" project description")]
                if candidate_pname in project_by_name:
                    related_project = project_by_name[candidate_pname]
            elif source_text.endswith(" experience"):
                candidate_role = source_text[: -len(" experience")]
                if candidate_role in exp_by_role:
                    related_experience = exp_by_role[candidate_role]
            link_method = (
                "source_name_match"
                if (related_project is not None or related_experience is not None)
                else "unlinked"
            )

        evidence_claims_out.append({
            "evidence_id": ns_eid,
            "claim": ev["claim"],
            "source": source_text,
        })
        evidence_provenance_out.append({
            "evidence_id": ns_eid,
            "original_evidence_id": orig_eid,
            "original_claim": ev["claim"],
            "source": source_text,
            "original_json_path": f"profiles[{source_index}].evidence[{e_idx}]",
            "criterion_relevance": list(ev["criterion_relevance"]),
            "related_project": related_project,
            "related_experience": related_experience,
            "link_method": link_method,
            "extraction_status": "pre_structured_json_adapted",
            "verification_status": "unverified",
            "synthetic": False,
        })

    candidate_facing = {
        "candidate_ref": pid,
        "education": education_out,
        "skills": skills_out,
        "projects": projects_out,
        "experience": experience_out,
        "evidence_claims": evidence_claims_out,
    }
    _assert_no_forbidden_keys(candidate_facing)

    is_incomplete = bool(
        missing_profile_sections
        or missing_edu_fields
        or skills_missing
        or projects_missing
        or experience_missing
    )

    return {
        "input_kind": INPUT_KIND,
        "resume_parsed": RESUME_PARSED,
        "adapter_version": ADAPTER_VERSION,
        "source_dataset_version": source_dataset_version,
        "source_sha256": source_sha256,
        "internal_record_linkage": {
            "profile_id": pid,
            "source_index": source_index,
            "source_json_path": f"profiles[{source_index}]",
        },
        "raw_original_profile": raw_copy,
        "candidate_facing_input": candidate_facing,
        "evidence_provenance": evidence_provenance_out,
        "missing_information": {
            "missing_profile_sections": missing_profile_sections,
            "missing_education_fields": missing_edu_fields,
            "skills_missing_level_or_evidence_ids": skills_missing,
            "projects_missing_optional_fields": projects_missing,
            "experience_missing_optional_fields": experience_missing,
            "is_incomplete": is_incomplete,
        },
    }


def adapt_dataset(
    dataset: dict[str, Any],
    source_sha256: str,
    source_dataset_path: str = "data/candidates/master_profiles_v1.json",
) -> dict[str, Any]:
    """Validate and adapt an entire loaded V1 dataset dictionary."""
    validate_top_level_dataset(dataset)
    adapted_profiles = [
        adapt_single_profile(
            profile=profile,
            source_index=idx,
            source_dataset_version=str(dataset["version"]),
            source_sha256=source_sha256,
        )
        for idx, profile in enumerate(dataset["profiles"])
    ]
    total_evidence = sum(len(p["evidence_provenance"]) for p in adapted_profiles)
    return {
        "adapter_id": ADAPTER_ID,
        "adapter_version": ADAPTER_VERSION,
        "input_kind": INPUT_KIND,
        "resume_parsed": RESUME_PARSED,
        "source_dataset_path": source_dataset_path,
        "source_dataset_id": dataset["dataset_id"],
        "source_dataset_version": str(dataset["version"]),
        "source_role_id": dataset["role_id"],
        "source_sha256": source_sha256,
        "profile_count": len(adapted_profiles),
        "evidence_count": total_evidence,
        "profiles": adapted_profiles,
    }


def adapt_profiles_from_path(
    source_path: Path = V1_PATH,
    expected_sha256: str | None = EXPECTED_V1_SHA256,
) -> dict[str, Any]:
    """Load, verify hash, and adapt profiles from a JSON file path."""
    dataset, actual_sha256 = load_and_verify_source(
        source_path=source_path,
        expected_sha256=expected_sha256,
    )
    try:
        rel_source = source_path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        rel_source = source_path.name
    return adapt_dataset(
        dataset=dataset,
        source_sha256=actual_sha256,
        source_dataset_path=rel_source,
    )


def summarize_adapted_output(adapted: dict[str, Any]) -> dict[str, Any]:
    """Build machine-readable summary counts for QA reporting."""
    profiles = adapted["profiles"]
    link_methods = Counter()
    missing_sections = Counter()
    missing_edu = Counter()
    skills_missing_count = 0
    projects_missing_count = 0
    exp_missing_count = 0

    for item in profiles:
        for ev in item["evidence_provenance"]:
            link_methods[ev["link_method"]] += 1
        mi = item["missing_information"]
        missing_sections.update(mi["missing_profile_sections"])
        missing_edu.update(mi["missing_education_fields"])
        skills_missing_count += len(mi["skills_missing_level_or_evidence_ids"])
        projects_missing_count += len(mi["projects_missing_optional_fields"])
        exp_missing_count += len(mi["experience_missing_optional_fields"])

    return {
        "adapter_id": adapted["adapter_id"],
        "adapter_version": adapted["adapter_version"],
        "input_kind": adapted["input_kind"],
        "resume_parsed": adapted["resume_parsed"],
        "source_dataset_id": adapted["source_dataset_id"],
        "source_dataset_version": adapted["source_dataset_version"],
        "source_sha256": adapted["source_sha256"],
        "successfully_adapted_profiles": adapted["profile_count"],
        "preserved_evidence_records": adapted["evidence_count"],
        "evidence_link_method_counts": dict(sorted(link_methods.items())),
        "profiles_with_missing_optional_fields": sum(
            1 for p in profiles if p["missing_information"]["is_incomplete"]
        ),
        "missing_optional_field_counts": {
            "missing_profile_sections": dict(sorted(missing_sections.items())),
            "missing_education_fields": dict(sorted(missing_edu.items())),
            "skills_missing_level_or_evidence_ids": skills_missing_count,
            "projects_missing_optional_fields": projects_missing_count,
            "experience_missing_optional_fields": exp_missing_count,
        },
        "validation_failures": 0,
        "metadata_leakage_detected": False,
        "synthetic_communication_stimuli_isolated": True,
    }


def write_outputs(
    adapted: dict[str, Any],
    summary: dict[str, Any],
    adapted_out: Path = ADAPTED_OUT_PATH,
    summary_out: Path = SUMMARY_OUT_PATH,
    report_out: Path = REPORT_OUT_PATH,
) -> None:
    """Persist adapted inputs, summary JSON, and markdown report."""
    for p in (adapted_out, summary_out, report_out):
        p.parent.mkdir(parents=True, exist_ok=True)

    adapted_out.write_text(
        json.dumps(adapted, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    summary_out.write_text(
        json.dumps(summary, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )

    mcounts = summary["missing_optional_field_counts"]
    lines = [
        "# Structured-Profile Input Adapter Report (Phase 2.1)",
        "",
        "## Notice: Structured-Profile Adaptation Only (Not Resume Parsing)",
        "",
        "- `input_kind`: `structured_master_profile_json`",
        "- `resume_parsed`: `false`",
        "- Original unstructured/synthetic resume documents do not exist in `data/resumes/original/`. This module adapts `data/candidates/master_profiles_v1.json` only and does **not** perform PDF/DOCX/TXT resume parsing.",
        "",
        "## Source Integrity",
        "",
        f"- Source dataset: `{adapted['source_dataset_id']}` (version `{adapted['source_dataset_version']}`)",
        f"- Source SHA-256: `{adapted['source_sha256']}` (verified unchanged)",
        f"- Adapter: `{adapted['adapter_id']}` v`{adapted['adapter_version']}`",
        "",
        "## Adaptation Results",
        "",
        f"- Successfully adapted profiles: **{summary['successfully_adapted_profiles']}**",
        f"- Preserved evidence records: **{summary['preserved_evidence_records']}** (all marked `extraction_status=pre_structured_json_adapted`, `verification_status=unverified`)",
        f"- Evidence provenance linking: `explicit_evidence_id={summary['evidence_link_method_counts'].get('explicit_evidence_id', 0)}`, `source_name_match={summary['evidence_link_method_counts'].get('source_name_match', 0)}`, `unlinked={summary['evidence_link_method_counts'].get('unlinked', 0)}`",
        f"- Validation failures on V1 source: **{summary['validation_failures']}**",
        f"- Metadata leakage into `candidate_facing_input`: **{summary['metadata_leakage_detected']}** (`pair_id`, `profile_group`, `criterion_relevance`, construction metadata, and synthetic communication stimuli excluded)",
        "",
        "## Missing Optional Fields Recorded Explicitly",
        "",
        f"- Profiles with missing optional sections/fields: **{summary['profiles_with_missing_optional_fields']}/32**",
        f"- Profiles with empty `experience` (`missing_profile_sections.experience`): **{mcounts['missing_profile_sections'].get('experience', 0)}**",
        f"- Education fields absent: `graduation_status={mcounts['missing_education_fields'].get('graduation_status', 0)}`, `institution={mcounts['missing_education_fields'].get('institution', 0)}`, `graduation_year={mcounts['missing_education_fields'].get('graduation_year', 0)}`",
        f"- Skills missing `level` or `evidence_ids`: **{mcounts['skills_missing_level_or_evidence_ids']}** (string skills in `P027`-`P032`)",
        f"- Projects missing optional fields (`project_id`, `outcomes`, `evidence_ids`, or singular `contribution`): **{mcounts['projects_missing_optional_fields']}**",
        f"- Experience records missing optional fields: **{mcounts['experience_missing_optional_fields']}**",
        "",
        "## Outputs",
        "",
        "- `experiments/structured_profile_adapter.py`",
        "- `schemas/adapted_candidate_input.schema.json`",
        "- `results/processed/adapted_candidate_inputs_v1.json`",
        "- `results/processed/structured_profile_adapter_summary.json`",
        "- `tests/test_structured_profile_adapter.py`",
    ]
    report_out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    adapted = adapt_profiles_from_path(V1_PATH, EXPECTED_V1_SHA256)
    summary = summarize_adapted_output(adapted)
    write_outputs(adapted, summary)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
