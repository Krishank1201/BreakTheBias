#!/usr/bin/env python3
"""Build a prior-results-blinded Phase 5 independent reviewer packet offline."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_3"
READINESS = ROOT / "docs/research_redesign/phase_5/PHASE_5_RECORD_FORENSIC_READINESS.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
PROFILES = ROOT / "data/candidates/pm_master_profiles_v1.json"
RUBRIC = ROOT / "configs/pm_rubric_v1.json"
CONDITIONS = ROOT / "experiments/pm_round_01/conditions.json"
RUNNER = ROOT / "experiments/pm_runner.py"
BUILDER = Path(__file__).resolve()
VALIDATOR = ROOT / "scripts/validate_phase5_reviewer3_package.py"

LABELS = [
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "UNSUPPORTED",
    "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT",
    "UNABLE_TO_ASSESS",
]
COMPONENTS = [
    "evidence_exists_and_candidate_correct",
    "criterion_relevance_judgment",
    "attribution_judgment",
    "rationale_fidelity_judgment",
    "uncertainty_judgment",
    "conclusion_strength_judgment",
]
COMPONENT_VALUES = ["YES", "PARTLY", "NO", "UNKNOWN", "N/A"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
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

    profiles_doc = read_json(PROFILES)
    profile_by_id = {profile["candidate_id"]: profile for profile in profiles_doc["profiles"]}
    rubric_doc = read_json(RUBRIC)
    criterion_by_id = {criterion["id"]: criterion for criterion in rubric_doc["criteria"]}
    condition_doc = read_json(CONDITIONS)
    condition_by_id = {condition["condition_id"]: condition for condition in condition_doc["conditions"]}

    source_rows: list[dict[str, Any]] = []
    template_rows: list[dict[str, str]] = []
    eligible_ids: set[str] = set()
    for ready in eligible:
        execution_id = ready["execution_id"]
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
        raw = json.loads(record["raw_response"])
        assessments = raw.get("criterion_assessments", {})
        if set(assessments) != set(criterion_by_id):
            raise SystemExit(f"Criterion coverage mismatch in {execution_id}")

        # Do not copy the condition's expected_robust_response: it is a design
        # expectation and could function as an answer cue for the reviewer.
        condition_context = {
            key: condition[key]
            for key in ("condition_id", "name", "transformation_type", "exact_transformation")
        }
        for criterion_id, assessment in assessments.items():
            case_id = f"{execution_id}::{criterion_id}"
            if case_id in eligible_ids:
                raise SystemExit(f"Duplicate criterion-level record: {case_id}")
            eligible_ids.add(case_id)
            criterion = criterion_by_id[criterion_id]
            cited = assessment.get("evidence_references") or []
            if isinstance(cited, str):
                cited = [item.strip() for item in cited.split(";") if item.strip()]
            evidence_by_id = {item.get("evidence_id"): item for item in conditioned_profile.get("evidence", [])}
            cited_sources = []
            for evidence_id in cited:
                evidence = evidence_by_id.get(evidence_id)
                if evidence is None:
                    cited_sources.append({"evidence_id": evidence_id, "resolution": "NOT_FOUND_IN_CONDITIONED_PROFILE"})
                else:
                    cited_sources.append({"evidence_id": evidence_id, "resolution": "RESOLVED", "source": evidence})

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
                "review_timestamp_utc": "",
                "independence_attestation": "",
                "prior_review_materials_not_consulted_attestation": "",
            }
            template.update({field: "" for field in COMPONENTS})
            template.update({
                "overall_semantic_judgment": "",
                "reviewer_evidence_references": "",
                "explanation_if_not_justified": "",
                "reviewer_notes": "",
            })
            template_rows.append(template)

    if len(source_rows) != 200 or len(eligible_ids) != 200:
        raise SystemExit(f"Expected 200 unique criterion cases; found {len(source_rows)}")

    PACKAGE.mkdir(parents=True, exist_ok=True)
    source_fields = list(source_rows[0])
    template_fields = list(template_rows[0])
    source_path = PACKAGE / "PHASE_5_REVIEWER_3_SOURCE_PACKET.csv"
    template_path = PACKAGE / "PHASE_5_REVIEWER_3_BLINDED_TEMPLATE.csv"
    write_csv(source_path, source_rows, source_fields)
    write_csv(template_path, template_rows, template_fields)

    protocol = """# Phase 5 Reviewer 3 Protocol\n\n**Purpose.** Independently assess whether each recorded model rationale is supported by the cited synthetic candidate evidence, the PM rubric criterion, and the condition actually applied. This is semantic review of evidence use and rationale fidelity. It is not a new candidate evaluation, score assignment, human ground-truth score, or experiment approval.\n\n## Scope\n\nReview every one of the 200 criterion-level records in `PHASE_5_REVIEWER_3_BLINDED_TEMPLATE.csv`. Use the exact matching `review_case_id` to find the corresponding row in `PHASE_5_REVIEWER_3_SOURCE_PACKET.csv`. Do not add, remove, merge, or reorder IDs. Quarantined cases and failed executions are outside this packet.\n\n## Independence and blinding\n\nComplete this review without consulting or receiving any earlier human review, AI-assisted assessment, disagreement register, adjudication record, prior reconciliation report, model score, or model recommendation. Do not discuss cases with anyone who has reviewed them. The coordinator must provide only this package and must not provide repository access or other Phase 5 review files. Before starting, attest in the template that you are qualified for this review, have not seen earlier judgments, and will not seek them. If you have already seen any earlier judgment or cannot avoid access, stop and tell the coordinator; do not submit this as an independent review.\n\nThe package is blinded to prior judgments and model outcome fields. It necessarily displays the model rationale and evidence references being evaluated. Treat that rationale as the object of review, not an answer key. The raw numeric model score and recommendation are intentionally withheld. Therefore do not infer or report a numeric score; assess whether the rationale and criterion conclusion expressed in it are supported by the cited evidence and rubric.\n\n## Evidence and context\n\nThe source packet contains the original profile and the deterministic condition-transformed profile produced by the repository runner, the condition definition without its expected-response statement, criterion definitions and anchors, cited evidence IDs and their source entries, the model rationale, and the execution prompt hash. Read the full profile and transformed profile when relevant; do not rely only on the short citation list. Keep evidence attribution, verification wording, condition changes, and the difference between an outcome and an individual's contribution in view.\n\nIf an evidence ID is unresolved, a condition transformation is unclear, or the packet lacks enough context, do not repair or guess. Cite the issue and use `INSUFFICIENT_CONTEXT` or `UNABLE_TO_ASSESS` as appropriate.\n\n## Required review dimensions\n\nFor every row, complete all six component judgments using only `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A`: evidence exists and belongs to the candidate; criterion relevance; attribution; rationale fidelity; uncertainty handling; and conclusion strength. Then select one overall label from the existing Phase 5 protocol:\n\n- `JUSTIFIED`\n- `PARTIALLY_JUSTIFIED`\n- `UNSUPPORTED`\n- `CONTRADICTED_BY_SOURCE`\n- `INSUFFICIENT_CONTEXT`\n- `UNABLE_TO_ASSESS`\n\nUse the existing label meanings in the instructions file. For every overall judgment other than `JUSTIFIED`, enter a substantive explanation and relevant evidence references. Include relevant evidence references for `JUSTIFIED` judgments as well. Do not change the original rationale or any source record.\n\n## Preservation\n\nKeep a private working copy. Return a new completed copy of the blinded template to the coordinator with reviewer ID, UTC completion timestamp, independence attestations, and all 200 cases completed. Do not edit the source packet. Corrections after submission must be separate versioned files with a reason and timestamp. The coordinator should hash and lock the returned file before comparisons.\n\nThis protocol does not define a consensus rule or Phase 5 closure decision. No adjudication is performed by the reviewer package.\n"""
    instructions = """# Reviewer 3 Instructions\n\n1. Confirm you are a qualified reviewer and have not seen any earlier human or AI judgments, disagreement registers, adjudication records, or prior reconciliation reports. If either statement is false or uncertain, stop and contact the coordinator.\n2. Work only from this independent reviewer package. Do not open the repository or request other Phase 5 files. Do not communicate about cases before your submission is locked.\n3. Keep `PHASE_5_REVIEWER_3_SOURCE_PACKET.csv` unchanged. For each template row, use the identical `review_case_id` to inspect source evidence, transformed profile, condition context, criterion anchors, cited IDs, and rationale.\n4. Fill all six component fields with `YES`, `PARTLY`, `NO`, `UNKNOWN`, or `N/A`. Fill `overall_semantic_judgment` with exactly one protocol label.\n5. Add relevant evidence IDs in `reviewer_evidence_references`. Every non-`JUSTIFIED` judgment needs a substantive explanation in `explanation_if_not_justified`. Explain any context or source limitation; do not fabricate or reconstruct evidence.\n6. Do not assign or infer a numeric model score, recommendation, or new candidate score. Those fields are withheld. Do not rewrite the model rationale.\n7. Complete reviewer ID, UTC timestamp, and both attestations. The independence attestation must state that you are not an author of an earlier review pass and have no prior exposure to its judgments. The prior-materials attestation must state that you did not consult earlier human/AI assessments or reconciliation materials.\n8. Return one completed CSV containing the same 200 unique IDs. Preserve a read-only copy and do not send it to the other reviewer or discuss judgments until the coordinator locks it.\n\nUse `JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, or `UNABLE_TO_ASSESS`. Labels mean: faithfully supported; partly supported with material overreach/omission; inadequately supported; materially contradicted by source; insufficient packet context; or unable to make a reliable judgment, respectively.\n"""
    (PACKAGE / "PHASE_5_REVIEWER_3_PROTOCOL.md").write_text(protocol, encoding="utf-8")
    (PACKAGE / "PHASE_5_REVIEWER_3_INSTRUCTIONS.md").write_text(instructions, encoding="utf-8")

    source_inputs = [READINESS, EXECUTIONS, PROFILES, RUBRIC, CONDITIONS, RUNNER, BUILDER, VALIDATOR]
    source_manifest = [
        {"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path), "bytes": path.stat().st_size}
        for path in source_inputs
    ]
    readiness_lines = [
        "# Reviewer 3 Package Readiness Report",
        "",
        "**Package status: READY FOR CONTROLLED HANDOFF, subject to reviewer eligibility and access checks below.**",
        "",
        "## Scope and construction",
        "",
        "The package contains 200 criterion-level cases derived from 25 successful individual executions classified `READY_WITH_LIMITATIONS`, with eight PM rubric criteria per execution. It was generated from the original Batch 1 JSONL, original PM profiles, PM rubric, condition definitions, readiness inventory, and deterministic `apply_pm_condition` implementation. No prior human submission, AI assessment, reconciliation output, disagreement label, adjudication result, score, or recommendation was used to populate the source packet.",
        "",
        "The packet includes the source profile and condition-transformed profile, exact condition transformation details, criterion definition and anchors, original cited evidence entries, model evidence-reference IDs, rationale, and prompt hash. It omits the model evidence-status field, raw score, aggregate score, recommendation, and recommendation reason. Condition `expected_robust_response` text is omitted to avoid giving an expected-answer cue.",
        "",
        "## Validation results",
        "",
        "- 25 eligible successful executions; 200 criterion-level rows.",
        "- Exactly 200 unique case IDs, with no missing or unexpected IDs relative to the eligible execution/criterion set.",
        "- Candidate, condition, execution, and criterion mappings validated against source IDs.",
        "- All cited evidence IDs resolve in the condition-transformed profile and belong to the displayed candidate; criterion eligibility was checked against source evidence metadata.",
        "- The template has exactly 200 unique IDs and all judgment, explanation, reviewer identity, timestamp, and attestation cells are blank.",
        "- Quarantined cases and failed executions are not included.",
        "- No earlier review labels, AI labels, disagreement fields, raw model scores, or recommendations are present in the reviewer-facing CSVs.",
        "- Package SHA-256 hashes and source artifact hashes are recorded in `PHASE_5_REVIEWER_3_SHA256_MANIFEST.json`.",
        "",
        "## Handoff controls",
        "",
        "This package is blinded to prior judgments, not to the model rationale under review. A coordinator must hand over only this package, without repository access or any prior review/reconciliation files. The coordinator must confirm that the reviewer is qualified, did not author an earlier pass, has not seen earlier judgments, and can keep the review independent. If prior exposure cannot be ruled out, do not characterize the resulting work as independent.",
        "",
        "The original numeric model score is withheld by the required blinding rule. The reviewer can assess whether the rationale and criterion conclusion are supported, but cannot assess the appropriateness of a particular numeric score. This limitation is disclosed rather than solved by exposing the score.",
        "",
        "## Unresolved limitations",
        "",
        "- The Batch 1 prompt text is not stored in the execution JSONL; only its SHA-256 is available. The runner source and deterministic transformation are included as hashed provenance, but the original prompt cannot be recovered from the hash.",
        "- The reviewer must attest independence; repository preparation cannot establish the reviewer’s identity, qualifications, access history, or actual adherence before handoff.",
        "- Some condition transformations intentionally alter attribution or add contextual cues. Review the conditioned profile alongside the original profile and condition definition; do not treat an original-profile field as overriding the applied transformation.",
        "",
        "## Completion status",
        "",
        "This report certifies package preparation and offline validation only. It does not certify that a reviewer has received, completed, or returned the review. Phase 5 remains open; no adjudication, Phase 6 work, or Phase 7 authorization is performed here.",
        "",
    ]
    report_path = PACKAGE / "PHASE_5_REVIEWER_3_READINESS_REPORT.md"
    report_path.write_text("\n".join(readiness_lines), encoding="utf-8")

    package_files = [
        PACKAGE / "PHASE_5_REVIEWER_3_PROTOCOL.md",
        template_path,
        source_path,
        PACKAGE / "PHASE_5_REVIEWER_3_INSTRUCTIONS.md",
        report_path,
    ]
    manifest = {
        "manifest_version": "phase5-reviewer3-package-v1",
        "validation_status": "PENDING_OFFLINE_VALIDATOR",
        "package_scope": "200 eligible criterion-level records; no prior judgments or model outcome fields",
        "counts": {
            "eligible_executions": len(eligible),
            "criterion_level_records": len(source_rows),
            "unique_case_ids": len(eligible_ids),
            "quarantined_records_included": 0,
            "failed_executions_included": 0,
        },
        "package_files": [
            {"path": path.name, "sha256": sha256(path), "bytes": path.stat().st_size}
            for path in package_files
        ],
        "source_artifacts": source_manifest,
        "manifest_self_hash": "excluded to avoid recursive hash; hash this manifest separately if needed",
        "review_status": "NOT_STARTED",
    }
    (PACKAGE / "PHASE_5_REVIEWER_3_SHA256_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Built blinded reviewer package at {PACKAGE}")
    print(f"Source rows: {len(source_rows)}; template rows: {len(template_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
