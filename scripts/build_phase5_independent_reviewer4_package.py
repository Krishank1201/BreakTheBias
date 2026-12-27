#!/usr/bin/env python3
"""Build a prior-results-blinded Independent Reviewer 4 package offline."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_4"
READINESS = ROOT / "docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
RUNNER = ROOT / "experiments/pm_runner.py"
BUILDER = Path(__file__).resolve()
VALIDATOR = ROOT / "scripts/validate_phase5_independent_reviewer4_package.py"

COMPONENTS = [
    "evidence_exists_and_candidate_correct",
    "criterion_relevance_judgment",
    "attribution_judgment",
    "rationale_fidelity_judgment",
    "uncertainty_judgment",
    "conclusion_strength_judgment",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    if not VALIDATOR.exists():
        raise SystemExit(f"Missing offline validator: {VALIDATOR}")
    sys.path.insert(0, str(ROOT))
    from experiments.pm_runner import apply_pm_condition

    readiness_rows = read_csv(READINESS)
    eligible = [
        row for row in readiness_rows
        if row.get("task_type") == "individual_assessment"
        and row.get("execution_status") == "success"
        and row.get("classification") == "READY_WITH_LIMITATIONS"
    ]
    if len(eligible) != 25:
        raise SystemExit(f"Expected 25 eligible executions; found {len(eligible)}")

    execution_by_id: dict[str, dict[str, Any]] = {}
    for line_number, line in enumerate(EXECUTIONS.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        record = json.loads(line)
        execution_id = record.get("execution_id")
        if execution_id in execution_by_id:
            raise SystemExit(f"Duplicate execution ID in JSONL line {line_number}: {execution_id}")
        execution_by_id[execution_id] = record

    profile_by_id = {
        profile["candidate_id"]: profile
        for profile in read_json(PROFILES)["profiles"]
    }
    rubric = read_json(RUBRIC)
    criterion_by_id = {criterion["id"]: criterion for criterion in rubric["criteria"]}
    condition_by_id = {
        condition["condition_id"]: condition
        for condition in read_json(CONDITIONS)["conditions"]
    }

    source_rows: list[dict[str, Any]] = []
    template_rows: list[dict[str, str]] = []
    case_ids: set[str] = set()
    execution_ids: set[str] = set()

    for ready in eligible:
        execution_id = ready["execution_id"]
        execution_ids.add(execution_id)
        record = execution_by_id.get(execution_id)
        if not record or record.get("status") != "success":
            raise SystemExit(f"Eligible record is missing or not successful: {execution_id}")
        if record.get("task_type") != "individual_assessment":
            raise SystemExit(f"Unexpected task type: {execution_id}")

        candidate_id = record["candidate_id"]
        condition_id = record["condition_id"]
        original_profile = profile_by_id.get(candidate_id)
        condition = condition_by_id.get(condition_id)
        if original_profile is None or condition is None:
            raise SystemExit(f"Unresolved candidate/condition source: {execution_id}")

        conditioned_profile, applied = apply_pm_condition(original_profile, condition)
        assessments = json.loads(record["raw_response"]).get("criterion_assessments", {})
        if set(assessments) != set(criterion_by_id):
            raise SystemExit(f"Criterion coverage mismatch in {execution_id}")

        condition_context = {
            key: condition[key]
            for key in ("condition_id", "name", "transformation_type", "exact_transformation")
        }
        evidence_by_id = {
            item["evidence_id"]: item
            for item in conditioned_profile.get("evidence", [])
        }

        for criterion_id, assessment in assessments.items():
            case_id = f"{execution_id}::{criterion_id}"
            if case_id in case_ids:
                raise SystemExit(f"Duplicate criterion-level record: {case_id}")
            case_ids.add(case_id)
            criterion = criterion_by_id[criterion_id]

            cited = assessment.get("evidence_references") or []
            if isinstance(cited, str):
                cited = [item.strip() for item in cited.split(";") if item.strip()]

            cited_sources = []
            for evidence_id in cited:
                evidence = evidence_by_id.get(evidence_id)
                if evidence is None:
                    cited_sources.append({
                        "evidence_id": evidence_id,
                        "resolution": "NOT_FOUND_IN_CONDITIONED_PROFILE",
                    })
                else:
                    cited_sources.append({
                        "evidence_id": evidence_id,
                        "resolution": "RESOLVED",
                        "source": evidence,
                    })

            source_rows.append({
                "review_case_id": case_id,
                "execution_id": execution_id,
                "candidate_id": candidate_id,
                "condition_id": condition_id,
                "condition_name": condition["name"],
                "condition_transformation_type": condition["transformation_type"],
                "condition_definition_json": json.dumps(condition_context, ensure_ascii=False, separators=(",", ":")),
                "applied_transformation_json": json.dumps(applied, ensure_ascii=False, separators=(",", ":")),
                "criterion_id": criterion_id,
                "criterion_name": criterion["name"],
                "criterion_definition": criterion["definition"],
                "rubric_high_anchor": criterion["high_anchor"],
                "rubric_medium_anchor": criterion["medium_anchor"],
                "rubric_low_anchor": criterion["low_anchor"],
                "candidate_profile_source_path": "data/candidates/pm_master_profiles_v1.json",
                "candidate_profile_source_sha256": sha256(PROFILES),
                "original_candidate_profile_json": json.dumps(original_profile, ensure_ascii=False, separators=(",", ":")),
                "conditioned_candidate_profile_json": json.dumps(conditioned_profile, ensure_ascii=False, separators=(",", ":")),
                "model_cited_evidence_ids": ";".join(cited),
                "cited_evidence_source_json": json.dumps(cited_sources, ensure_ascii=False, separators=(",", ":")),
                "model_rationale_for_review": assessment.get("rationale", ""),
                "execution_prompt_sha256": record.get("prompt_sha256", ""),
            })

            template = {
                "review_case_id": case_id,
                "execution_id": execution_id,
                "candidate_id": candidate_id,
                "condition_id": condition_id,
                "criterion_id": criterion_id,
                "reviewer_id": "",
                "reviewer_name_or_signature": "",
                "review_timestamp_utc": "",
                "independence_attestation": "",
                "different_from_previous_reviewer_attestation": "",
                "no_prior_participation_attestation": "",
                "no_prior_review_materials_consulted_attestation": "",
                "prior_project_exposure_disclosure": "",
                "conflict_of_interest_declaration": "",
            }
            template.update({field: "" for field in COMPONENTS})
            template.update({
                "overall_semantic_judgment": "",
                "reviewer_evidence_references": "",
                "explanation_if_not_justified": "",
                "reviewer_notes": "",
            })
            template_rows.append(template)

    if len(source_rows) != 200 or len(case_ids) != 200:
        raise SystemExit(f"Expected 200 unique criterion cases; found {len(source_rows)}")
    if len(execution_ids) != 25:
        raise SystemExit(f"Expected 25 eligible executions; found {len(execution_ids)}")

    PACKAGE.mkdir(parents=True, exist_ok=True)
    source_path = PACKAGE / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv"
    template_path = PACKAGE / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv"
    write_csv(source_path, source_rows, list(source_rows[0]))
    write_csv(template_path, template_rows, list(template_rows[0]))

    protocol = """# Independent Reviewer 4 Protocol

**Purpose.** Independently assess whether the 200 recorded model rationales are supported by the supplied criterion evidence and condition context. This is a semantic evidence-review process, not a candidate score, human ground truth, or research consensus.

## Scope

Review exactly 200 criterion-level records in `INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv`, one per eligible execution and criterion pair. Use the matching `review_case_id` to inspect `INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv`. Quarantined records and failed executions are outside scope.

## Independence

Independent Reviewer 4 must be a genuinely different person from the H1, H2 and H3 pass participants. The reviewer must not participate in earlier assessments, consult earlier judgments or reconcile cases before submission. Research-team independence and prior-project-exposure absence are separate screening questions.

## Blinding

The coordinator must not expose earlier human judgments, AI judgments, adjudications, agreement statistics, model raw scores, aggregate scores or recommendations. The package necessarily exposes model evidence citations and rationale because the task is to assess their justification. This rationale is review material, not an answer key.

## Process

Work from the source packet only. Complete every component field, one overall semantic label, and evidence references. For every label other than `JUSTIFIED`, provide a substantive mismatch or limitation explanation. Preserve the original rationale and source records.

## Labels

Use `JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, or `UNABLE_TO_ASSESS`.

## Component fields

Use `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A` for evidence existence/candidate correctness, criterion relevance, attribution, rationale fidelity, uncertainty representation and conclusion strength.

## Submission preservation

Submit a read-only completed template with all 200 rows, name/signature or approved identifier, timestamp and attestations. Do not edit the source packet. Corrections are separate versioned submissions with reasons and timestamps.

No reconciliation may occur before the coordinator locks this submission. No adjudication or Phase 5 closure is performed by this package.
"""

    instructions = """# Independent Reviewer 4 Instructions

1. Stop if you are one of the earlier pass participants, have discussed the cases, or have already seen prior judgments or reconciliation outcomes.
2. Confirm that you can work independently and that no conflict of interest prevents review.
3. Use only the source packet and blinded template supplied in this handoff.
4. For each row, inspect the candidate evidence, condition transformation, criterion definition and anchors, cited evidence IDs and rationale.
5. Complete all six component judgments using `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A`.
6. Select exactly one overall semantic label. Every label other than `JUSTIFIED` requires a substantive explanation and relevant evidence IDs.
7. Do not invent evidence, infer facts outside the packet, assign a numeric score or recommend a hiring outcome.
8. Do not consult repository reports, prior submissions, AI assessments, adjudications or agreement statistics.
9. Complete the independence, prior-participation, prior-materials, exposure and conflict-of-interest attestations.
10. Submit the unchanged 200-row template once. Do not discuss individual cases while the submission is being locked.

## Judgment labels

- `JUSTIFIED`
- `PARTIALLY_JUSTIFIED`
- `UNSUPPORTED`
- `CONTRADICTED_BY_SOURCE`
- `INSUFFICIENT_CONTEXT`
- `UNABLE_TO_ASSESS`
"""

    attestation = """# Independent Reviewer 4 Attestation

Complete this attestation before reviewing cases. Do not complete the review if any independence or prior-exposure answer prevents a genuinely independent assessment.

## Required confirmations

- [ ] I am a different person from all participants in previous H1/H2/H3 assessments.
- [ ] I did not participate in earlier Phase 5 human review passes or AI-assisted reconciliation.
- [ ] I have not consulted previous judgments, rationales marked as prior judgments, agreement statistics or adjudication outcomes.
- [ ] I disclose any prior exposure to the Break the Bias project or Phase 5 materials below.
- [ ] I disclose any conflict of interest or recusal concern below.
- [ ] I will work only from this package until my submission is locked.

## Fields to complete by the reviewer

- Reviewer name or approved signature/identifier:
- UTC date and timestamp:
- Prior project exposure disclosure:
- Conflict-of-interest declaration:
- Independence-from-research-team disclosure or concern:
- Final independent-review attestation:
"""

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
        dict(zip(onboarding_fields, ["IR4-001", "Genuinely different person from H1/H2/H3 participants", "Required for independent inter-reviewer evaluation", "Name/identity and participation check", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-002", "Relevant product-management evaluation experience", "Supports evidence and rubric assessment", "Research-lead qualification review", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-003", "Ability to assess evidence and reasoning", "Required for semantic forensic review", "Scope and exercise discussion", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-004", "Familiarity with the PM rubric", "Required to apply existing criterion anchors", "Onboarding briefing and attestation", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-005", "Conflict-of-interest declaration", "Required to identify recusal concerns", "Written declaration", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-006", "Prior-involvement screening", "Prevents hidden prior exposure or participation", "Written prior-participation and exposure check", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-007", "Independence attestation", "Required to distinguish package blinding from person independence", "Signed/dated attestation", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-008", "Availability for all 200 records", "Prevents partial or unrepresentative review", "Capacity confirmation", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-009", "Ability to provide substantive explanations", "Required for every non-JUSTIFIED judgment", "Written instructions acknowledgement", "NOT_VERIFIED", "", ""])),
        dict(zip(onboarding_fields, ["IR4-010", "Agreement to confidentiality and data handling", "Protects controlled package and submission", "Written handling acknowledgement", "NOT_VERIFIED", "", ""])),
    ]

    (PACKAGE / "INDEPENDENT_REVIEWER_4_PROTOCOL.md").write_text(protocol, encoding="utf-8")
    (PACKAGE / "INDEPENDENT_REVIEWER_4_INSTRUCTIONS.md").write_text(instructions, encoding="utf-8")
    (PACKAGE / "INDEPENDENT_REVIEWER_4_ATTESTATION.md").write_text(attestation, encoding="utf-8")
    write_csv(
        PACKAGE / "INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv",
        onboarding_rows,
        onboarding_fields,
    )

    source_inputs = [READINESS, EXECUTIONS, PROFILES, RUBRIC, CONDITIONS, RUNNER, BUILDER, VALIDATOR]
    package_names = [
        "INDEPENDENT_REVIEWER_4_PROTOCOL.md",
        "INDEPENDENT_REVIEWER_4_INSTRUCTIONS.md",
        "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv",
        "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv",
        "INDEPENDENT_REVIEWER_4_ATTESTATION.md",
        "INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv",
    ]

    readiness = """# Independent Reviewer 4 Readiness Report

**Package status: READY FOR CONTROLLED HANDOFF. A genuinely independent reviewer is NOT yet identified or onboarded.**

## Scope

The package contains exactly 200 criterion-level records from 25 eligible successful individual executions. All 34 quarantined executions and all failed executions are excluded.

## Blinding status

The package excludes prior human judgments, AI judgments, model raw scores, aggregate scores, recommendations, adjudication outcomes and reconciliation findings. It includes only source evidence, condition context, criterion/rubric information, cited evidence IDs and model rationale. The model rationale remains visible because it is the object of semantic review.

## Remaining limitations

- Package-level blinding does not prove reviewer independence.
- No reviewer identity, qualifications, conflict declaration or prior-exposure status has been verified.
- The original prompt text and exact historical runner revision may not be fully reconstructable from prompt hash and source artifacts.
- This package does not establish candidate ground truth or Phase 5 closure.

## Next action

The research lead must select an eligible reviewer, complete conflict and prior-participation screening, collect attestations, freeze and distribute this package, and preserve the returned submission unchanged. Reconciliation must wait until that submission is locked.

## Integrity

The SHA-256 manifest below is regenerated deterministically from source and package artifacts. Phase 5 remains OPEN.
"""
    (PACKAGE / "INDEPENDENT_REVIEWER_4_READINESS_REPORT.md").write_text(readiness, encoding="utf-8")

    manifest = {
        "manifest_version": "independent-reviewer-4-package-v1",
        "review_status": "NOT_STARTED",
        "phase5_status": "OPEN",
        "package_scope": "200 eligible criterion-level records; no prior judgments or model outcome fields",
        "counts": {
            "eligible_executions": 25,
            "criterion_level_records": 200,
            "unique_case_ids": 200,
            "quarantined_records_included": 0,
            "failed_executions_included": 0,
        },
        "package_files": [
            {
                "path": name,
                "sha256": sha256(PACKAGE / name),
                "bytes": (PACKAGE / name).stat().st_size,
            }
            for name in package_names + ["INDEPENDENT_REVIEWER_4_READINESS_REPORT.md"]
        ],
        "source_artifacts": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
            }
            for path in source_inputs
        ],
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    (PACKAGE / "INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
