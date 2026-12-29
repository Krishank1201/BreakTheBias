#!/usr/bin/env python3
"""Build deterministic Phase 6 preparation artifacts without human judgments."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/research_redesign/phase_6/preparation"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
PROTOCOL = ROOT / "docs/research_redesign/human_review/phase_6/PHASE_6_HUMAN_EVALUATION_PROTOCOL.md"
SCORING = ROOT / "docs/research_redesign/human_review/phase_6/PHASE_6_SCORING_GUIDE.md"
REVIEWER1_TEMPLATE = ROOT / "docs/research_redesign/human_review/phase_6/PHASE_6_REVIEWER_1_TEMPLATE.csv"
REVIEWER2_TEMPLATE = ROOT / "docs/research_redesign/human_review/phase_6/PHASE_6_REVIEWER_2_TEMPLATE.csv"
ADJUDICATION_TEMPLATE = ROOT / "docs/research_redesign/human_review/phase_6/PHASE_6_ADJUDICATION_TEMPLATE.csv"
ATTESTATION = ROOT / "docs/research_redesign/human_review/phase_6/PHASE_6_REVIEWER_ATTESTATION.md"
BUILDER = Path(__file__).resolve()
VALIDATOR = ROOT / "scripts/validate_phase6_preparation_package.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_output_dir(output_dir: Path) -> Path:
    """Return a canonical, safe destination that contains no existing files."""
    if not isinstance(output_dir, Path):
        raise ValueError("Output directory must be a pathlib.Path")
    if ".." in output_dir.parts:
        raise ValueError("Output directory must not contain parent traversal")

    output_path = output_dir.absolute()
    for candidate in (output_path, *output_path.parents):
        if candidate.is_symlink():
            raise ValueError(f"Output path must not traverse a symbolic link: {candidate}")

    resolved = output_path.resolve()
    if resolved == ROOT or resolved in ROOT.parents:
        raise ValueError("Output directory must not be the repository root or one of its parents")
    if ROOT in resolved.parents and resolved != OUT.resolve():
        raise ValueError("Only the designated Phase 6 output directory is allowed inside the repository")
    if resolved.exists():
        if not resolved.is_dir():
            raise ValueError(f"Output path is not a directory: {resolved}")
        try:
            next(resolved.iterdir())
        except StopIteration:
            pass
        else:
            raise FileExistsError(f"Output directory is not empty: {resolved}")
    return resolved


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_text_new(path: Path, content: str, encoding: str = "utf-8") -> None:
    """Create a package file without replacing a path that already exists."""
    with path.open("x", encoding=encoding) as handle:
        handle.write(content)


def text_file_byte_size(content: str, encoding: str = "utf-8") -> int:
    """Measure bytes produced by the platform-default text newline translation."""
    translated = content if os.linesep == "\n" else content.replace("\n", os.linesep)
    return len(translated.encode(encoding))


def serialize_manifest_with_self_size(manifest: dict[str, object]) -> str:
    """Serialize a manifest until its recorded byte count matches its file size."""
    self_entries = [
        item for item in manifest["deliverables"]
        if item.get("path") == "PHASE_6_PREPARATION_MANIFEST.json"
    ]
    if len(self_entries) != 1:
        raise ValueError("Manifest must contain exactly one self deliverable entry")
    self_entry = self_entries[0]

    for _ in range(32):
        serialized = json.dumps(manifest, indent=2) + "\n"
        actual_size = text_file_byte_size(serialized)
        if self_entry.get("bytes") == actual_size:
            return serialized
        self_entry["bytes"] = actual_size
    raise ValueError("Manifest self byte-count calculation did not converge")


def run(output_dir: Path = OUT) -> dict[str, object]:
    output_dir = validate_output_dir(output_dir)
    profiles_doc = json.loads(PROFILES.read_text(encoding="utf-8"))
    rubric = json.loads(RUBRIC.read_text(encoding="utf-8"))
    profiles = profiles_doc["profiles"]
    criteria = rubric["criteria"]

    if len(profiles) != 6:
        raise ValueError("Expected six candidate profiles")
    if len(criteria) != 8:
        raise ValueError("Expected eight PM criteria")

    candidate_ids = [profile["candidate_id"] for profile in profiles]
    criterion_ids = [criterion["id"] for criterion in criteria]
    if len(set(candidate_ids)) != 6:
        raise ValueError("Duplicate candidate ID")
    if len(set(criterion_ids)) != 8:
        raise ValueError("Duplicate criterion ID")

    evidence_index_rows = []
    reviewer_template_rows = []
    evidence_ids_seen: set[str] = set()
    for profile in profiles:
        evidence_by_id = {item["evidence_id"]: item for item in profile["evidence"]}
        evidence_ids_seen.update(evidence_by_id)
        for criterion in criteria:
            criterion_id = criterion["id"]
            mapped = [
                item for item in profile["evidence"]
                if criterion_id in item.get("relevant_criteria", [])
            ]
            evidence_ids = [item["evidence_id"] for item in mapped]
            evidence_descriptions = " | ".join(
                f"{item['evidence_id']}: {item['description']} "
                f"[attribution={item.get('attribution', '')}; "
                f"verification={item.get('verification_status', '')}]"
                for item in mapped
            )
            evidence_index_rows.append({
                "candidate_id": profile["candidate_id"],
                "criterion_id": criterion_id,
                "criterion_name": criterion["name"],
                "criterion_definition": criterion["definition"],
                "rubric_high_anchor": criterion["high_anchor"],
                "rubric_medium_anchor": criterion["medium_anchor"],
                "rubric_low_anchor": criterion["low_anchor"],
                "insufficient_evidence_condition": criterion["insufficient_evidence_condition"],
                "do_not_infer": criterion["do_not_infer"],
                "evidence_ids": ";".join(evidence_ids),
                "direct_evidence": evidence_descriptions,
                "inference_status": "DIRECT_EVIDENCE_MAPPED" if mapped else "MISSING_FROM_CRITERION_MAPPING",
                "missing_evidence_note": "" if mapped else "No candidate-local evidence is mapped to this criterion.",
                "original_profile_evidence_only": "YES",
                "quarantined_execution_excluded": "YES",
                "proposed_pm_c4_or_pm_c8_clarification_status": (
                    "PROPOSED_NOT_APPROVED"
                    if criterion_id in {"PM-C4", "PM-C8"}
                    else "NOT_APPLICABLE"
                ),
            })

            reviewer_template_rows.append({
                "candidate_id": profile["candidate_id"],
                "criterion_id": criterion_id,
                "criterion_name": criterion["name"],
                "criterion_definition": criterion["definition"],
                "rubric_high_anchor": criterion["high_anchor"],
                "rubric_medium_anchor": criterion["medium_anchor"],
                "rubric_low_anchor": criterion["low_anchor"],
                "insufficient_evidence_condition": criterion["insufficient_evidence_condition"],
                "do_not_infer": criterion["do_not_infer"],
                "original_profile_evidence_mapped_to_criterion": evidence_descriptions,
                "raw_score_0_to_20_or_null": "",
                "evidence_status": "",
                "evidence_ids": "",
                "written_justification": "",
                "confidence_level": "",
                "reviewer_id": "",
                "review_timestamp_utc": "",
                "abstention_reason": "",
            })

    if len(evidence_index_rows) != 48:
        raise ValueError("Expected 48 candidate-criterion evidence rows")
    if len(reviewer_template_rows) != 48:
        raise ValueError("Expected 48 reviewer template rows")

    output_dir.mkdir(parents=True, exist_ok=True)
    index_fields = list(evidence_index_rows[0])
    reviewer_fields = list(reviewer_template_rows[0])
    write_csv(output_dir / "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv", evidence_index_rows, index_fields)
    write_csv(output_dir / "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv", reviewer_template_rows, reviewer_fields)
    write_csv(output_dir / "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv", reviewer_template_rows, reviewer_fields)

    onboarding_fields = [
        "check_id",
        "requirement",
        "why_required",
        "verification_method",
        "status",
        "evidence_reference",
        "notes",
    ]
    onboarding_rows = [
        {"check_id": "P6-001", "requirement": "Two genuinely distinct human reviewers", "why_required": "The protocol requires independent initial judgments.", "verification_method": "Identity/participation and conflict screening", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-002", "requirement": "Relevant product-management evaluation experience", "why_required": "Supports informed criterion scoring.", "verification_method": "Research-lead qualification review", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-003", "requirement": "Ability to distinguish evidence from inference", "why_required": "Prevents unsupported competence claims.", "verification_method": "Onboarding briefing and attestation", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-004", "requirement": "Familiarity with PM-C1–PM-C8 rubric anchors", "why_required": "Required for consistent 0–20 or null judgments.", "verification_method": "Training/check of rubric rules", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-005", "requirement": "Conflict-of-interest declaration", "why_required": "Identifies recusal or independence concerns.", "verification_method": "Signed written declaration", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-006", "requirement": "Prior project/Phase 5/Phase 6 exposure disclosure", "why_required": "Establishes whether blinding is possible.", "verification_method": "Prior-participation and access screening", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-007", "requirement": "Commitment not to consult model or peer judgments before submission", "why_required": "Preserves independent initial scores.", "verification_method": "Separate handoff and written attestation", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-008", "requirement": "Availability for all 48 cells", "why_required": "Avoids incomplete reviewer coverage.", "verification_method": "Capacity confirmation", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-009", "requirement": "Agreement to preserve raw submissions and confidentiality", "why_required": "Protects audit trail and review independence.", "verification_method": "Signed data-handling acknowledgement", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
        {"check_id": "P6-010", "requirement": "Approval of packet disclosure choice", "why_required": "Education/employer name cues are a methodological choice.", "verification_method": "Research-lead approval record", "status": "NOT_VERIFIED", "evidence_reference": "", "notes": ""},
    ]
    write_csv(output_dir / "PHASE_6_REVIEWER_ONBOARDING_CHECKLIST.csv", onboarding_rows, onboarding_fields)

    gap_report = """# Phase 6 Readiness and Gap Report

**Status: PREPARATION_ONLY. No human scores, adjudication or ground truth have been created.**

## Existing infrastructure found

- A Phase 6 human evaluation protocol exists, specifying 6 candidates, 8 criteria and 48 cells per reviewer.
- A proposed scoring guide exists, preserving original rubric anchors and clearly marking numeric sub-bands as proposed and unapproved.
- Reviewer 1, Reviewer 2 and adjudication CSV templates exist and are blank.
- A reviewer attestation form exists.
- A reconstructed specification and PM reviewer handbook describe independent scoring and disagreement triggers.

## Methodological gaps

1. Actual independent reviewer identities and qualifications are not established.
2. The two template files do not prove two genuinely independent people.
3. The evidence packet disclosure choice for education/employer metadata remains proposed.
4. PM-C4 and PM-C8 numeric/overlap rules remain unapproved.
5. Adjudicator role and third-person requirement are unresolved.
6. Final aggregation of non-triggered cells is not approved.
7. Null, contradiction and confidence handling are present but require explicit approval and validation.
8. Completion thresholds and reviewer-level missingness rules are not approved.
9. A dedicated Phase 6 validator and reproducible package builder are now supplied.

## Evidence package

The source index contains exactly 48 candidate-criterion rows. It uses original baseline profile evidence only and excludes condition transformations, quarantined executions and model outputs.

## Ground-truth status

No evidence index row or template is a human ground-truth judgment. Evidence existence is not ground truth. Human evaluation remains required.
"""
    write_text_new(output_dir / "PHASE_6_READINESS_AND_GAP_REPORT.md", gap_report)

    reviewer1 = """# Phase 6 Reviewer 1 Handoff Instructions

**Status: Preparation-only package. Do not submit invented judgments.**

1. Review only `PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv` and the source evidence reference index.
2. Score PM-C1–PM-C8 for PM01–PM06 only, using original baseline evidence.
3. Use 0–20 or null only when evidence status is `INSUFFICIENT_EVIDENCE`.
4. Cite exact evidence IDs and explain missing or ambiguous evidence.
5. Do not consult model outputs, prior reviewer results, AI drafts, Phase 5 conclusions or another reviewer.
6. Preserve the 48-row template and submit one locked copy with reviewer ID, timestamp and attestation.

Original rubric rules remain authoritative. Proposed PM-C4/PM-C8 clarifications are not approved and must not be used as binding policy.
"""
    write_text_new(output_dir / "PHASE_6_REVIEWER_1_HANDOFF_INSTRUCTIONS.md", reviewer1)

    reviewer2 = """# Phase 6 Reviewer 2 Handoff Instructions

**Status: Preparation-only package. Do not submit invented judgments.**

1. Review only `PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv` and the source evidence reference index.
2. Score PM-C1–PM-C8 for PM01–PM06 only, using original baseline evidence.
3. Use 0–20 or null only when evidence status is `INSUFFICIENT_EVIDENCE`.
4. Cite exact evidence IDs and explain missing or ambiguous evidence.
5. Do not consult model outputs, prior reviewer results, AI drafts, Phase 5 conclusions or the other reviewer’s work.
6. Submit independently and do not receive the first reviewer’s completed sheet before locking this submission.

Original rubric rules remain authoritative. Proposed PM-C4/PM-C8 clarifications are not approved and must not be used as binding policy.
"""
    write_text_new(output_dir / "PHASE_6_REVIEWER_2_HANDOFF_INSTRUCTIONS.md", reviewer2)

    adjudication = """# Phase 6 Adjudication Workflow

1. Lock both initial reviewer submissions and verify exactly 48 cells each.
2. Compute score gaps and evidence-status disagreements only after lock.
3. Trigger adjudication when absolute score gap is greater than 3 or evidence statuses differ.
4. Identify the exact source evidence and competing interpretations.
5. Preserve both initial values unchanged.
6. Obtain the adjudicator decision, status/score or unresolved state, evidence references, rationale and dissent.
7. Do not average null or conflicting results automatically.
8. Keep final reference construction separate until a non-triggered aggregation rule is approved.
9. Validate the adjudicated dataset against reviewer originals and evidence mappings.

Whether the adjudicator may be a third person or one of the two reviewers remains an approval item.
"""
    write_text_new(output_dir / "PHASE_6_ADJUDICATION_WORKFLOW.md", adjudication)

    statistical = """# Phase 6 Statistical Analysis Plan

## Unit of analysis

The initial unit is candidate × criterion × reviewer. Six candidates and eight criteria yield 48 cells per reviewer and 96 initial reviewer-cell judgments if complete.

## Planned metrics

- exact numeric agreement;
- within-3-point agreement;
- criterion-level exact agreement;
- evidence-status agreement;
- missing/null rate;
- absolute score gap distribution;
- adjudication trigger frequency;
- criterion-level and reviewer-level disagreement summaries;
- weighted Cohen's kappa when the ordinal scale and missingness assumptions are stated and appropriate.

## Missing data

Report denominators by criterion and candidate. Do not impute missing reviewer scores. Null is distinct from numeric zero and must use `INSUFFICIENT_EVIDENCE`.

## Confidence and generalization

Report confidence intervals only if the sample/cluster assumptions are defensible. The six-candidate synthetic profile set is not a population sample and does not support population-level generalization.

## Interpretation limits

Agreement does not prove validity or ground truth. Reliability estimates describe this small synthetic reference process only. No independent reliability claim is made until genuinely independent reviewers complete submissions.
"""
    write_text_new(output_dir / "PHASE_6_STATISTICAL_ANALYSIS_PLAN.md", statistical)

    approval_fields = [
        "approval_id",
        "approval_item",
        "responsible_role",
        "required_evidence",
        "dependency",
        "current_status",
        "blocking",
        "approval_date",
        "evidence_reference",
        "notes",
    ]
    approval_rows = [
        {"approval_id": "P6-APP-001", "approval_item": "Two genuine independent reviewer identities and qualifications", "responsible_role": "Research lead", "required_evidence": "Names/approved IDs, qualifications, conflict and prior-exposure attestations", "dependency": "None", "current_status": "NOT_STARTED", "blocking": "true", "approval_date": "", "evidence_reference": "", "notes": ""},
        {"approval_id": "P6-APP-002", "approval_item": "Education/employer metadata disclosure choice", "responsible_role": "Research lead", "required_evidence": "Approved packet design and bias limitation", "dependency": "None", "current_status": "NOT_STARTED", "blocking": "true", "approval_date": "", "evidence_reference": "", "notes": ""},
        {"approval_id": "P6-APP-003", "approval_item": "Numeric sub-band and final aggregation rules", "responsible_role": "Research lead", "required_evidence": "Approved scoring interpretation and aggregation policy", "dependency": "None", "current_status": "NOT_STARTED", "blocking": "true", "approval_date": "", "evidence_reference": "", "notes": ""},
        {"approval_id": "P6-APP-004", "approval_item": "PM-C4 and PM-C8 proposed clarification treatment", "responsible_role": "Research lead", "required_evidence": "Separate approval for original versus clarification rubric", "dependency": "None", "current_status": "NOT_STARTED", "blocking": "true", "approval_date": "", "evidence_reference": "", "notes": ""},
        {"approval_id": "P6-APP-005", "approval_item": "Adjudicator role and unresolved-case policy", "responsible_role": "Research lead", "required_evidence": "Named adjudicator rule, threshold and final-reference policy", "dependency": "P6-APP-001", "current_status": "NOT_STARTED", "blocking": "true", "approval_date": "", "evidence_reference": "", "notes": ""},
        {"approval_id": "P6-APP-006", "approval_item": "Submission preservation, privacy and completeness criteria", "responsible_role": "Research lead", "required_evidence": "Retention, lock, correction and completion policy", "dependency": "P6-APP-001", "current_status": "NOT_STARTED", "blocking": "true", "approval_date": "", "evidence_reference": "", "notes": ""},
        {"approval_id": "P6-APP-007", "approval_item": "Phase 6 acceptance threshold", "responsible_role": "Research lead", "required_evidence": "Approved completeness, agreement and adjudication acceptance criteria", "dependency": "P6-APP-001;P6-APP-003;P6-APP-005;P6-APP-006", "current_status": "NOT_STARTED", "blocking": "true", "approval_date": "", "evidence_reference": "", "notes": ""},
    ]
    write_csv(output_dir / "PHASE_6_APPROVAL_GATE.csv", approval_rows, approval_fields)

    package_names = [
        "PHASE_6_READINESS_AND_GAP_REPORT.md",
        "PHASE_6_SOURCE_EVIDENCE_REFERENCE_INDEX.csv",
        "PHASE_6_REVIEWER_ONBOARDING_CHECKLIST.csv",
        "PHASE_6_REVIEWER_1_HANDOFF_INSTRUCTIONS.md",
        "PHASE_6_REVIEWER_2_HANDOFF_INSTRUCTIONS.md",
        "PHASE_6_ADJUDICATION_WORKFLOW.md",
        "PHASE_6_STATISTICAL_ANALYSIS_PLAN.md",
        "PHASE_6_APPROVAL_GATE.csv",
        "PHASE_6_REVIEWER_1_BLIND_TEMPLATE.csv",
        "PHASE_6_REVIEWER_2_BLIND_TEMPLATE.csv",
        "PHASE_6_ADJUDICATION_TEMPLATE.csv",
    ]
    phase6_adjudication = read_csv(ADJUDICATION_TEMPLATE)
    if len(phase6_adjudication) != 48:
        raise ValueError("Existing Phase 6 adjudication template must contain 48 rows")

    manifest = {
        "manifest_type": "PHASE_6_PREPARATION_PACKAGE",
        "status": "PREPARATION_ONLY",
        "phase6_status": "PREPARATION_ONLY",
        "execution_authorized": False,
        "counts": {
            "candidates": len(candidate_ids),
            "criteria": len(criterion_ids),
            "source_evidence_cells": len(evidence_index_rows),
            "reviewer_template_cells": len(reviewer_template_rows),
            "adjudication_template_cells": len(phase6_adjudication),
        },
        "source_artifacts": [
            {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path), "bytes": path.stat().st_size}
            for path in (PROFILES, RUBRIC, CONDITIONS, PROTOCOL, SCORING, REVIEWER1_TEMPLATE, REVIEWER2_TEMPLATE, ADJUDICATION_TEMPLATE, ATTESTATION, BUILDER, VALIDATOR)
        ],
        "deliverables": [],
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    write_text_new(
        output_dir / "PHASE_6_ADJUDICATION_TEMPLATE.csv",
        ADJUDICATION_TEMPLATE.read_text(encoding="utf-8-sig"),
    )
    package_names.append("PHASE_6_ADJUDICATION_TEMPLATE.csv")
    # Remove duplicate if already appended.
    package_names = list(dict.fromkeys(package_names))
    manifest["deliverables"] = [
        {
            "path": name,
            "sha256": sha256(output_dir / name),
            "bytes": (output_dir / name).stat().st_size,
        }
        for name in package_names
    ]
    manifest["deliverables"].append({
        "path": "PHASE_6_PREPARATION_MANIFEST.json",
        "sha256": "excluded",
        "bytes": 0,
    })
    manifest_text = serialize_manifest_with_self_size(manifest)
    write_text_new(output_dir / "PHASE_6_PREPARATION_MANIFEST.json", manifest_text)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=OUT)
    args = parser.parse_args()
    manifest = run(args.output_dir)
    print(json.dumps({"status": manifest["status"], "counts": manifest["counts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
