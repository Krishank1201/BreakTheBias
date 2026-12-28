#!/usr/bin/env python3
"""Read-only validator for the Phase 5 final closure readiness package."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any


PACKAGE_RELATIVE = Path("docs/research_redesign/phase_5/final_closure_audit")
MANIFEST_NAME = "PHASE_5_FINAL_CLOSURE_AUDIT_MANIFEST.json"
ALLOWED_STATUSES = {
    "READY_FOR_RESEARCH_LEAD_ACCEPTANCE",
    "NOT_READY_BLOCKERS_REMAIN",
    "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS",
}
REQUIRED_PACKAGE_FILES = {
    "PHASE_5_REQUIREMENTS_EVIDENCE_MATRIX.csv",
    "PHASE_5_CONSOLIDATED_EVIDENCE_REGISTER.csv",
    "PHASE_5_BLOCKER_REGISTER.csv",
    "PHASE_5_BASELINE_INVENTORY.csv",
    "PHASE_5_FINAL_CLOSURE_READINESS_REPORT.md",
    "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_PACKAGE.md",
    "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_TEMPLATE.md",
    "PHASE_5_READINESS_DECISION_RULES.md",
    "build_final_closure_audit.py",
    "validate_final_closure_audit.py",
    MANIFEST_NAME,
}
REQUIRED_CORE = {
    "closure_policy": "docs/research_redesign/phase_5/closure/PHASE_5_MINIMUM_CLOSURE_REQUIREMENTS.md",
    "batch1_executions": "experiments/pm_round_01/batch_01/executions.jsonl",
    "closure_checklist": "docs/research_redesign/phase_5/closure/PHASE_5_MASTER_CLOSURE_CHECKLIST.csv",
    "closure_manifest": "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
    "approval_register": "docs/research_redesign/governance/MASTER_APPROVAL_REGISTER.csv",
    "r4_submission": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv",
    "r4_attestation": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ATTESTATION.md",
    "r4_onboarding": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv",
    "pm03_manifest": "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_MANIFEST.json",
    "pm03_decision": "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md",
    "quarantine_register": "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MASTER_REGISTER.csv",
    "quarantine_executions": "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv",
    "quarantine_manifest": "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MANIFEST.json",
    "lead_form": "docs/research_redesign/phase_5/closure/PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md",
    "governance_manifest": "docs/research_redesign/phase_5/governance_reconciliation/GOVERNANCE_RECONCILIATION_MANIFEST.json",
    "paper_manifest": "docs/research_paper/RESEARCH_PAPER_MANIFEST.json",
}
HUMAN_DECISION_COLUMNS = (
    "human_source_evidence_existence",
    "human_candidate_attribution",
    "human_criterion_eligibility",
    "human_reference_validity",
    "human_recoverability_assessment",
    "human_impact_assessment",
    "proposed_treatment",
    "supporting_evidence",
    "evidence_examined",
    "human_rationale",
    "disposition",
    "changes_analytical_eligibility",
    "adjudicator_id",
    "adjudicator_qualification",
    "conflict_of_interest_declaration",
    "independence_attestation",
    "decision_timestamp_utc",
    "research_lead_acceptance",
    "research_lead_identity",
    "research_lead_acceptance_rationale",
    "approval_reference",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _all_blank(rows: list[dict[str, str]], columns: tuple[str, ...]) -> bool:
    return all(not row.get(column, "").strip() for row in rows for column in columns)


def _blank_form(path: Path, fields: tuple[str, ...]) -> bool:
    text = path.read_text(encoding="utf-8")
    if re.search(r"^\s*-\s*\[[xX]\]", text, flags=re.MULTILINE):
        return False
    for field in fields:
        if not re.search(rf"^{re.escape(field)}\s*$", text, flags=re.MULTILINE):
            return False
    return True


def _historical_pin_mismatches(root: Path, closure: dict[str, Any]) -> list[str]:
    entries = closure.get("source_artifacts", [])
    findings: list[str] = []
    for suffix, label in (
        ("PHASE_5_FINAL_COMPLETION_AUDIT.md", "completion audit"),
        ("INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json", "Reviewer 4 manifest"),
    ):
        pin = next((row for row in entries if row.get("path", "").endswith(suffix)), None)
        if not pin:
            findings.append(f"historical pin for {label} is absent")
            continue
        path = root / pin["path"]
        if not path.is_file():
            findings.append(f"current {label} source is absent")
        elif pin.get("sha256") != _sha256(path) or pin.get("size_bytes") != path.stat().st_size:
            findings.append(f"historical closure pin does not match current {label} bytes")
    return findings


def _inspect_source_state(root: Path) -> tuple[str, list[str], dict[str, Any]]:
    errors: list[str] = []
    missing = [relative for relative in REQUIRED_CORE.values() if not (root / relative).is_file()]
    if missing:
        return (
            "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS",
            [f"Required source is missing: {relative}" for relative in missing],
            {},
        )
    try:
        checklist = _csv(root / REQUIRED_CORE["closure_checklist"])
        approvals = _csv(root / REQUIRED_CORE["approval_register"])
        r4 = _csv(root / REQUIRED_CORE["r4_submission"])
        onboarding = _csv(root / REQUIRED_CORE["r4_onboarding"])
        quarantine = _csv(root / REQUIRED_CORE["quarantine_register"])
        executions = _csv(root / REQUIRED_CORE["quarantine_executions"])
        closure = _json(root / REQUIRED_CORE["closure_manifest"])
        pm03 = _json(root / REQUIRED_CORE["pm03_manifest"])
        qmanifest = _json(root / REQUIRED_CORE["quarantine_manifest"])
        governance = _json(root / REQUIRED_CORE["governance_manifest"])
        paper = _json(root / REQUIRED_CORE["paper_manifest"])
        raw_executions = [
            json.loads(line)
            for line in (root / REQUIRED_CORE["batch1_executions"]).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        r4_attestation_blank = _blank_form(
            root / REQUIRED_CORE["r4_attestation"],
            (
                "- Reviewer name or approved signature/identifier:",
                "- UTC date and timestamp:",
                "- Prior project exposure disclosure:",
                "- Conflict-of-interest declaration:",
                "- Independence-from-research-team disclosure or concern:",
                "- Final independent-review attestation:",
            ),
        )
        lead_form_blank = _blank_form(
            root / REQUIRED_CORE["lead_form"],
            (
                "- Research-lead name or approved identifier:",
                "- Decision:",
                "- Decision date:",
                "- Evidence/limitations reference:",
                "- Independent-review evidence reference:",
                "- PM03-C10/PM-C6 adjudication reference:",
                "- Quarantine disposition register reference:",
                "- Signature or accountable approval reference:",
                "- Notes:",
            ),
        )
        pm03_text = (root / REQUIRED_CORE["pm03_decision"]).read_text(encoding="utf-8")
        if "Decision status:** PENDING" not in pm03_text or pm03.get("formal_decision_entered") is not False:
            errors.append("PM03 adjudication source does not remain pending")
        if not r4_attestation_blank:
            errors.append("Reviewer 4's standalone attestation is not blank")
        if not lead_form_blank:
            errors.append("Existing research-lead acceptance form is not blank")
        r4_ids = [row.get("review_case_id", "") for row in r4]
        if len(r4) != 200 or len(set(r4_ids)) != 200 or any(not item for item in r4_ids):
            errors.append("Reviewer 4 submission is not exactly 200 unique review_case_id rows")
        if len(onboarding) != 10 or any(row.get("status") != "NOT_VERIFIED" for row in onboarding):
            errors.append("Reviewer 4 onboarding is missing or not fully NOT_VERIFIED")
        if any(row.get("status") != "PENDING" for row in checklist):
            errors.append("Phase 5 closure checklist contains a non-PENDING status")
        if len(checklist) != 4:
            errors.append("Phase 5 closure checklist no longer has the four governed rows")
        if len(quarantine) != 101 or len({row.get("issue_id", "") for row in quarantine}) != 101:
            errors.append("Quarantine register is not exactly 101 unique issue rows")
        if len(executions) != 34 or len({row.get("execution_id", "") for row in executions}) != 34:
            errors.append("Quarantine execution summary is not exactly 34 unique execution rows")
        if not _all_blank(quarantine, HUMAN_DECISION_COLUMNS):
            errors.append("Quarantine human decision or acceptance fields are populated")
        if qmanifest.get("counts", {}).get("human_decisions_completed") != 0:
            errors.append("Quarantine manifest reports completed human dispositions")
        p5_ids = {"APR-P5-IND-001", "APR-P5-C10-001", "APR-P5-QI-001", "APR-P5-EVID-001", "APR-P5-LEAD-001"}
        p5_approvals = [row for row in approvals if row.get("approval_id") in p5_ids]
        if len(p5_approvals) != 5 or any(row.get("current_status") not in {"BLOCKED", "AWAITING_REVIEW"} for row in p5_approvals):
            errors.append("Phase 5 approval register is incomplete or no longer shows pending blockers")
        phase = governance.get("research_status", {})
        if phase != {
            "phase5": "OPEN",
            "phase6": "PREPARATION_ONLY",
            "phase7": "UNAUTHORIZED",
            "execution_authorized": False,
        }:
            errors.append("Governance state differs from OPEN/PREPARATION_ONLY/UNAUTHORIZED/false")
        if paper.get("status") != "DRAFT_NOT_PUBLICATION_READY":
            errors.append("Preliminary paper status differs from DRAFT_NOT_PUBLICATION_READY")
        discrepancy = _historical_pin_mismatches(root, closure)
        batch1_statuses: dict[str, int] = {}
        for row in raw_executions:
            batch1_statuses[row.get("status", "")] = batch1_statuses.get(row.get("status", ""), 0) + 1
        if (
            len(raw_executions) != 66
            or len({row.get("execution_id") for row in raw_executions}) != 66
            or batch1_statuses != {"success": 64, "error": 2}
        ):
            errors.append("Raw Batch 1 JSONL differs from 66 unique records with 64 successes and 2 errors")
        state = {
            "checklist_pending": sum(row.get("status") == "PENDING" for row in checklist),
            "reviewer4_rows": len(r4),
            "reviewer4_unverified": sum(row.get("status") == "NOT_VERIFIED" for row in onboarding),
            "quarantine_issues": len(quarantine),
            "quarantine_executions": len(executions),
            "quarantine_decisions_completed": qmanifest.get("counts", {}).get("human_decisions_completed"),
            "historical_pin_mismatches": discrepancy,
            "reviewer4_attestation_blank": r4_attestation_blank,
            "lead_acceptance_form_blank": lead_form_blank,
            "batch1_records": len(raw_executions),
            "batch1_unique_execution_ids": len({row.get("execution_id") for row in raw_executions}),
            "batch1_status_counts": batch1_statuses,
        }
        if errors:
            return "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS", errors, state
        if (
            state["checklist_pending"]
            or state["reviewer4_unverified"]
            or state["quarantine_decisions_completed"] != 0
            or state["historical_pin_mismatches"]
        ):
            return "NOT_READY_BLOCKERS_REMAIN", [], state
        return "READY_FOR_RESEARCH_LEAD_ACCEPTANCE", [], state
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        return (
            "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS",
            [f"Unable to parse authoritative source record: {exc}"],
            {},
        )


def validate(root: Path | None = None) -> dict[str, Any]:
    repo_root = (root or Path(__file__).resolve().parents[4]).resolve()
    package_dir = repo_root / PACKAGE_RELATIVE
    errors: list[str] = []
    missing = sorted(name for name in REQUIRED_PACKAGE_FILES if not (package_dir / name).is_file())
    if missing:
        errors.extend(f"Required package artifact is missing: {name}" for name in missing)
        return {
            "status": "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS",
            "valid": False,
            "errors": errors,
            "source_state": {},
        }
    try:
        manifest = _json(package_dir / MANIFEST_NAME)
    except (OSError, ValueError) as exc:
        return {
            "status": "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS",
            "valid": False,
            "errors": [f"Manifest is missing or invalid JSON: {exc}"],
            "source_state": {},
        }
    if set(manifest.get("allowed_readiness_statuses", [])) != ALLOWED_STATUSES:
        errors.append("Manifest readiness vocabulary does not match the three allowed exact labels")
    if manifest.get("package_status") not in ALLOWED_STATUSES:
        errors.append("Manifest contains an unsupported readiness status")
    source_entries = manifest.get("source_artifacts", [])
    source_paths = [row.get("path", "") for row in source_entries]
    if len(source_paths) != len(set(source_paths)) or not source_paths:
        errors.append("Manifest source artifact paths are empty or duplicated")
    for relative in REQUIRED_CORE.values():
        if relative not in source_paths:
            errors.append(f"Manifest omits required closure source: {relative}")
    for entry in source_entries:
        relative = entry.get("path", "")
        path = repo_root / relative
        if not relative or not path.is_file():
            errors.append(f"Manifest source artifact is missing: {relative}")
        elif entry.get("sha256") != _sha256(path) or entry.get("bytes") != path.stat().st_size:
            errors.append(f"Source artifact hash/size mismatch: {relative}")
    output_entries = manifest.get("generated_artifacts", [])
    output_by_name = {Path(row.get("path", "")).name: row for row in output_entries}
    if set(output_by_name) != REQUIRED_PACKAGE_FILES - {MANIFEST_NAME}:
        errors.append("Manifest generated-artifact inventory does not match the package deliverables")
    for name, entry in output_by_name.items():
        path = package_dir / name
        if not path.is_file():
            errors.append(f"Manifest generated artifact is missing: {name}")
        elif entry.get("sha256") != _sha256(path) or entry.get("bytes") != path.stat().st_size:
            errors.append(f"Generated artifact hash/size mismatch: {name}")

    requirements = _csv(package_dir / "PHASE_5_REQUIREMENTS_EVIDENCE_MATRIX.csv")
    if {row.get("requirement_id") for row in requirements} != {
        "P5-MIN-001",
        "P5-MIN-002",
        "P5-MIN-003",
        "P5-MIN-004",
        "P5-MIN-005",
    }:
        errors.append("Requirements matrix does not preserve all five minimum closure requirements")
    evidence = _csv(package_dir / "PHASE_5_CONSOLIDATED_EVIDENCE_REGISTER.csv")
    inventory = _csv(package_dir / "PHASE_5_BASELINE_INVENTORY.csv")
    if not evidence or evidence != inventory:
        errors.append("Evidence register and baseline inventory are missing or inconsistent")
    if {row.get("file_path") for row in evidence} != set(source_paths):
        errors.append("Evidence register does not cover exactly the manifest source artifact set")
    blockers = _csv(package_dir / "PHASE_5_BLOCKER_REGISTER.csv")
    if len({row.get("blocker_id", "") for row in blockers}) != 5:
        errors.append("Blocker register does not contain five unique identified blockers")
    acceptance_template = (package_dir / "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_TEMPLATE.md").read_text(encoding="utf-8")
    if re.search(r"^\s*-\s*\[[xX]\]", acceptance_template, flags=re.MULTILINE):
        errors.append("Research-lead acceptance template contains a completed checkbox")
    for field in (
        "Research-lead identity / approved identifier:",
        "Qualification / authority evidence reference:",
        "Decision (one permitted label):",
        "Decision date/time (UTC):",
        "Accepted scope and limitations:",
        "Accepted artifact list and SHA-256 attachment:",
        "Independent-review evidence or approved deviation reference:",
        "PM03-C10/PM-C6 adjudication reference:",
        "101-issue / 34-execution disposition reference:",
        "Provenance exception disposition:",
        "Approval / signature reference:",
        "Notes:",
    ):
        if not re.search(rf"^{re.escape(field)}\s*$", acceptance_template, flags=re.MULTILINE):
            errors.append(f"Research-lead acceptance field is not blank: {field}")
    computed_status, source_errors, source_state = _inspect_source_state(repo_root)
    errors.extend(source_errors)
    if manifest.get("package_status") != computed_status:
        errors.append(
            f"Manifest readiness status {manifest.get('package_status')!r} does not match source-derived {computed_status!r}"
        )
    expected_governance = {
        "phase5_status": "OPEN",
        "phase6_status": "PREPARATION_ONLY",
        "phase7_status": "UNAUTHORIZED",
        "execution_authorized": False,
        "human_adjudication_performed": False,
        "research_lead_acceptance_recorded": False,
        "historical_outputs_modified": False,
        "provider_calls_performed": False,
        "experiment_runs_performed": False,
    }
    for key, value in expected_governance.items():
        if manifest.get(key) != value:
            errors.append(f"Manifest governance constraint is not preserved: {key}")
    final_status = computed_status
    if errors and computed_status != "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS":
        final_status = "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS"
    return {
        "status": final_status,
        "valid": not errors,
        "errors": errors,
        "source_state": source_state,
    }


if __name__ == "__main__":
    result = validate()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["valid"] else 1)
