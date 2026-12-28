#!/usr/bin/env python3
"""Build a source-hashed, preparation-only Phase 5 closure audit package."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "docs/research_redesign/phase_5/final_closure_audit"
ALLOWED_STATUSES = (
    "READY_FOR_RESEARCH_LEAD_ACCEPTANCE",
    "NOT_READY_BLOCKERS_REMAIN",
    "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS",
)
SOURCE_ROOTS = (
    "experiments/pm_round_01",
    "configs",
    "data/candidates",
    "data/annotations",
    "data/reviews",
    "docs/research_redesign/phase_5",
    "docs/research_redesign/human_review/phase_5",
    "docs/research_redesign/human_review/phase_6",
    "docs/research_redesign/governance",
    "docs/research_redesign/rubric_clarification_experiment",
    "docs/research_paper",
    "tests",
)
EXPLICIT_SOURCES = (
    "experiments/pm_runner.py",
    "scripts/validate_phase5_closure_package.py",
    "scripts/validate_phase5_independent_reviewer4_package.py",
    "scripts/validate_phase5_quarantine_adjudication.py",
    "scripts/validate_phase5_quarantine_forensic_package.py",
    "scripts/validate_phase5_adjudication_quarantine_packets.py",
    "scripts/validate_phase5_reviewer4_submission.py",
    "scripts/validate_reviewer4_reconciliation.py",
    "scripts/check_phase7_readiness.py",
    "scripts/check_phase7_readiness.py",
    "tests/test_phase5_closure_package.py",
    "tests/test_phase5_quarantine_adjudication.py",
    "tests/test_final_closure_audit.py",
)
CORE_PATHS = {
    "policy": "docs/research_redesign/phase_5/closure/PHASE_5_MINIMUM_CLOSURE_REQUIREMENTS.md",
    "checklist": "docs/research_redesign/phase_5/closure/PHASE_5_MASTER_CLOSURE_CHECKLIST.csv",
    "closure_manifest": "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
    "approval_register": "docs/research_redesign/governance/MASTER_APPROVAL_REGISTER.csv",
    "reviewer4_submission": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv",
    "reviewer4_attestation": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ATTESTATION.md",
    "reviewer4_onboarding": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv",
    "pm03_decision": "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md",
    "pm03_manifest": "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_MANIFEST.json",
    "quarantine_register": "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MASTER_REGISTER.csv",
    "quarantine_executions": "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv",
    "quarantine_manifest": "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MANIFEST.json",
    "lead_form": "docs/research_redesign/phase_5/closure/PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md",
    "governance_manifest": "docs/research_redesign/phase_5/governance_reconciliation/GOVERNANCE_RECONCILIATION_MANIFEST.json",
    "paper_manifest": "docs/research_paper/RESEARCH_PAPER_MANIFEST.json",
}
GENERATED_NAMES = (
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
)
MANIFEST_NAME = "PHASE_5_FINAL_CLOSURE_AUDIT_MANIFEST.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip()


def tracking_state(relative: str) -> str:
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", relative],
        cwd=ROOT,
        capture_output=True,
        text=True,
    ).returncode == 0
    status = git("status", "--porcelain=v1", "--untracked-files=all", "--", relative)
    if not tracked:
        return "UNTRACKED" if status else "NOT_TRACKED"
    if status.startswith(" M") or status.startswith("M "):
        return "TRACKED_MODIFIED"
    if status.startswith(" D") or status.startswith("D "):
        return "TRACKED_DELETED"
    return "TRACKED_CLEAN"


def read_csv(relative: str) -> list[dict[str, str]]:
    with (ROOT / relative).open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(name: str, headers: list[str], rows: list[dict[str, Any]]) -> None:
    path = OUT / name
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def category_for(relative: str) -> tuple[str, str, bool]:
    path = relative.lower()
    if "executions.jsonl" in path or "batch_01" in path:
        return "Batch 1 execution source", "Historical execution evidence", True
    if "experiments/pm_round_01" in path:
        return "Phase 5 experiment configuration or runner", "Historical execution provenance; source binding limitations are preserved", True
    if path.startswith("configs/"):
        return "Rubric or evaluation configuration", "Criterion and scoring interpretation source", True
    if "data/candidates" in path:
        if "proposed" in path or "stimuli" in path:
            return "Proposed or future candidate material", "Not the authoritative Phase 5 baseline without separate approval", True
        return "Original candidate profile", "Candidate source evidence", True
    if "human_review/phase_5" in path:
        if "submission" in path or "completed" in path or "reviewer_1" in path or "reviewer_2" in path or "reviewer_3" in path:
            return "Human review record or packet", "Human review evidence; identity/independence still requires separate verification", True
        return "Human review governance", "Reviewer eligibility, protocol, or attestation evidence", True
    if "pm03_c10_adjudication" in path or "adjudication" in path:
        return "Adjudication source or preparation", "Historical judgment or pending human decision", True
    if "quarantine" in path:
        return "Quarantine forensic or disposition source", "Forensic evidence or pending human disposition", True
    if "reconciliation" in path:
        return "Reconciliation or provenance record", "Derived comparison; not a human adjudication", True
    if "closure" in path or "final_completion_audit" in path:
        return "Phase 5 closure governance", "Closure requirement, tracker, or historical manifest", True
    if "governance" in path:
        return "Research governance record", "Approval or provenance evidence", True
    if "phase_6" in path:
        return "Phase 6 preparation dependency", "Preparation only; not Phase 5 closure evidence", True
    if "research_paper" in path:
        return "Preliminary research paper", "Draft synthesis and claim/limitation traceability", True
    if "rubric_clarification_experiment" in path:
        return "Unexecuted experiment preparation", "Preparation only; does not satisfy closure", True
    if "validate_phase5" in path or "check_phase7" in path:
        return "Validator source", "Engineering/governance check; not human research acceptance", False
    if "tests/" in path:
        return "Automated test source", "Technical validation only; not research closure", False
    if "annotations" in path or "reviews" in path:
        return "Advisory or auxiliary review input", "Not ground truth unless separately authorized", True
    return "Related source artifact", "Closure context; authority is source-specific", True


def protected_source(relative: str) -> bool:
    protected_prefixes = (
        "experiments/pm_round_01/",
        "configs/",
        "data/candidates/",
        "data/annotations/",
        "data/reviews/",
        "docs/research_redesign/human_review/phase_5/",
        "docs/research_redesign/phase_5/adjudication/",
        "docs/research_redesign/phase_5/forensic_analysis/",
        "docs/research_redesign/phase_5/reconciliation/",
        "docs/research_redesign/phase_5/variability_analysis/",
        "docs/research_redesign/phase_5/closure/",
        "docs/research_redesign/phase_5/quarantine_forensic_investigation/",
        "docs/research_redesign/governance/",
        "docs/research_paper/",
    )
    return relative.startswith(protected_prefixes) or relative.endswith(
        "docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md"
    )


def validation_state(relative: str) -> str:
    if "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv" in relative:
        return "PASS_STRUCTURALLY_VALID; IDENTITY_AND_INDEPENDENCE_UNVERIFIED"
    if "PM03_C10_ADJUDICATION_MANIFEST.json" in relative:
        return "PREPARATION_READY; HUMAN_DECISION_PENDING"
    if "QUARANTINE_DISPOSITION_MANIFEST.json" in relative:
        return "PREPARATION_READY; 101_HUMAN_DECISIONS_PENDING"
    if relative.endswith("RESEARCH_PAPER_MANIFEST.json"):
        return "PASS_DRAFT_NOT_PUBLICATION_READY"
    if "VALIDATION_REPORT" in relative.upper() or relative.endswith("_REPORT.md"):
        return "SOURCE_REPORT_PRESENT; NOT_REEXECUTED_BY_THIS_INVENTORY"
    return "NOT_INDEPENDENTLY_REVALIDATED"


def authority_for(relative: str) -> str:
    category, _, _ = category_for(relative)
    if "governance" in relative.lower() or "closure" in relative.lower():
        return "GOVERNANCE_OR_POLICY_SOURCE"
    if "data/candidates" in relative.lower() or "executions.jsonl" in relative.lower():
        return "PRIMARY_HISTORICAL_SOURCE"
    if "human_review/phase_5" in relative.lower():
        return "HUMAN_SUBMISSION_OR_REVIEW_PROTOCOL"
    if "paper" in relative.lower() or "reconciliation" in relative.lower() or "quarantine" in relative.lower():
        return "DERIVED_OR_PREPARATION_ARTIFACT"
    if "validator" in relative.lower() or "tests/" in relative.lower():
        return "ENGINEERING_VALIDATION_ONLY"
    return category.upper().replace(" ", "_")


def approval_state(relative: str) -> str:
    if relative.endswith("INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"):
        return "NOT_VERIFIED"
    if relative.endswith("INDEPENDENT_REVIEWER_4_ATTESTATION.md"):
        return "BLANK"
    if relative.endswith("PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md"):
        return "BLANK_NO_ACCEPTANCE"
    if "PM03_C10_ADJUDICATION" in relative.upper() and relative.endswith("MANIFEST.json"):
        return "PENDING_AUTHORIZED_HUMAN_ADJUDICATION"
    if "QUARANTINE_DISPOSITION_MANIFEST.json" in relative:
        return "HUMAN_DECISIONS_PENDING"
    if "MASTER_APPROVAL_REGISTER.csv" in relative:
        return "SOURCE_REGISTER; PHASE_5_APPROVALS_BLOCKED_OR_AWAITING_REVIEW"
    return "NO_APPROVAL_CLAIM"


def collect_sources() -> list[str]:
    sources: set[str] = set()
    out_relative = OUT.relative_to(ROOT).as_posix()
    for root_relative in SOURCE_ROOTS:
        directory = ROOT / root_relative
        if directory.is_dir():
            for path in directory.rglob("*"):
                if path.is_file():
                    relative = path.relative_to(ROOT).as_posix()
                    if (
                        not relative.startswith(out_relative + "/")
                        and "__pycache__" not in path.parts
                        and ".pytest_cache" not in path.parts
                        and path.suffix != ".pyc"
                    ):
                        sources.add(relative)
    for relative in EXPLICIT_SOURCES:
        if (ROOT / relative).is_file():
            sources.add(relative)
    return sorted(sources)


def derive_state() -> dict[str, Any]:
    checklist = read_csv(CORE_PATHS["checklist"])
    r4_rows = read_csv(CORE_PATHS["reviewer4_submission"])
    r4_onboarding = read_csv(CORE_PATHS["reviewer4_onboarding"])
    quarantine = read_csv(CORE_PATHS["quarantine_register"])
    executions = read_csv(CORE_PATHS["quarantine_executions"])
    approvals = read_csv(CORE_PATHS["approval_register"])
    closure_manifest = json.loads((ROOT / CORE_PATHS["closure_manifest"]).read_text(encoding="utf-8"))
    governance = json.loads((ROOT / CORE_PATHS["governance_manifest"]).read_text(encoding="utf-8"))
    pm03 = json.loads((ROOT / CORE_PATHS["pm03_manifest"]).read_text(encoding="utf-8"))
    quarantine_manifest = json.loads((ROOT / CORE_PATHS["quarantine_manifest"]).read_text(encoding="utf-8"))
    paper = json.loads((ROOT / CORE_PATHS["paper_manifest"]).read_text(encoding="utf-8"))
    raw_executions = [
        json.loads(line)
        for line in (ROOT / "experiments/pm_round_01/batch_01/executions.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    raw_statuses: dict[str, int] = {}
    for row in raw_executions:
        raw_statuses[row.get("status", "")] = raw_statuses.get(row.get("status", ""), 0) + 1

    r4_id_field = "review_case_id"
    r4_ids = [row.get(r4_id_field, "") for row in r4_rows]
    r4_unique = len(r4_ids) == len(set(r4_ids)) and all(r4_ids)
    pending = [row for row in checklist if row.get("status") != "COMPLETE"]
    q_decision_columns = [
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
    ]
    q_decisions_blank = all(
        not (row.get(column, "").strip())
        for row in quarantine
        for column in q_decision_columns
    )
    p5_approval_ids = {
        "APR-P5-IND-001",
        "APR-P5-C10-001",
        "APR-P5-QI-001",
        "APR-P5-EVID-001",
        "APR-P5-LEAD-001",
    }
    p5_approvals = [row for row in approvals if row.get("approval_id") in p5_approval_ids]
    audit_expected = next(
        (
            row
            for row in closure_manifest.get("source_artifacts", [])
            if row.get("path", "").endswith("PHASE_5_FINAL_COMPLETION_AUDIT.md")
        ),
        {},
    )
    r4_expected = next(
        (
            row
            for row in closure_manifest.get("source_artifacts", [])
            if row.get("path", "").endswith("INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json")
        ),
        {},
    )
    actual_audit = ROOT / "docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md"
    actual_r4_manifest = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json"
    provenance_mismatches = []
    if audit_expected and (
        audit_expected.get("sha256") != sha256(actual_audit)
        or audit_expected.get("size_bytes") != actual_audit.stat().st_size
    ):
        provenance_mismatches.append("historical closure pin does not match current completion audit")
    if r4_expected and (
        r4_expected.get("sha256") != sha256(actual_r4_manifest)
        or r4_expected.get("size_bytes") != actual_r4_manifest.stat().st_size
    ):
        provenance_mismatches.append("historical closure pin does not match current Reviewer 4 manifest")

    statuses = {
        "phase5": governance.get("research_status", {}).get("phase5"),
        "phase6": governance.get("research_status", {}).get("phase6"),
        "phase7": governance.get("research_status", {}).get("phase7"),
        "execution_authorized": governance.get("research_status", {}).get("execution_authorized"),
    }
    hard_blockers = []
    if len(r4_rows) != 200 or not r4_unique:
        hard_blockers.append("Reviewer 4 submission is not a structurally complete 200-row unique set")
    if len(r4_onboarding) != 10 or any(row.get("status") == "NOT_VERIFIED" for row in r4_onboarding):
        hard_blockers.append("Reviewer 4 qualification and independence prerequisites remain unverified")
    if len(quarantine) != 101 or len(executions) != 34 or not q_decisions_blank:
        hard_blockers.append("Quarantine issue/execution decisions are missing, malformed, or already populated")
    elif quarantine_manifest.get("counts", {}).get("human_decisions_completed") == 0:
        hard_blockers.append("All 101 issue and 34 execution human decisions remain pending")
    if statuses != {
        "phase5": "OPEN",
        "phase6": "PREPARATION_ONLY",
        "phase7": "UNAUTHORIZED",
        "execution_authorized": False,
    }:
        hard_blockers.append("Phase authorization state differs from the required fail-closed state")
    if pm03.get("formal_decision_entered") is False:
        hard_blockers.append("PM03-C10/PM-C6 awaits authorized human adjudication")
    if quarantine_manifest.get("counts", {}).get("human_decisions_completed") != 0:
        hard_blockers.append("Quarantine manifest reports completed human dispositions")
    if provenance_mismatches:
        hard_blockers.append("Historical source-manifest hash discrepancies remain unresolved")
    if any(row.get("approval_id") == "APR-P5-LEAD-001" and row.get("current_status") != "APPROVED" for row in approvals):
        hard_blockers.append("Accountable research-lead evidence/limitations acceptance is absent")
    if (
        len(raw_executions) != 66
        or len({row.get("execution_id") for row in raw_executions}) != 66
        or raw_statuses != {"success": 64, "error": 2}
    ):
        hard_blockers.append("Raw Batch 1 JSONL differs from the verified 66-record / 64-success / 2-error inventory")
    return {
        "checklist_rows": len(checklist),
        "pending_checklist_rows": len(pending),
        "reviewer4_rows": len(r4_rows),
        "reviewer4_unique_ids": len(set(r4_ids)),
        "reviewer4_onboarding_rows": len(r4_onboarding),
        "reviewer4_unverified_onboarding_rows": sum(row.get("status") == "NOT_VERIFIED" for row in r4_onboarding),
        "quarantine_issue_rows": len(quarantine),
        "quarantine_execution_rows": len(executions),
        "quarantine_decision_fields_blank": q_decisions_blank,
        "human_quarantine_decisions_completed": quarantine_manifest.get("counts", {}).get("human_decisions_completed"),
        "p5_approval_rows": len(p5_approvals),
        "phase_status": statuses,
        "pm03_decision_entered": pm03.get("formal_decision_entered"),
        "paper_status": paper.get("status"),
        "batch1_records": len(raw_executions),
        "batch1_unique_execution_ids": len({row.get("execution_id") for row in raw_executions}),
        "batch1_status_counts": raw_statuses,
        "historical_manifest_discrepancies": provenance_mismatches,
        "hard_blockers": hard_blockers,
        "readiness_status": (
            "NOT_READY_BLOCKERS_REMAIN" if hard_blockers else "READY_FOR_RESEARCH_LEAD_ACCEPTANCE"
        ),
    }


def baseline_row(relative: str, protected: bool) -> dict[str, Any]:
    path = ROOT / relative
    category, relationship, relevant = category_for(relative)
    try:
        last_commit = git("log", "-1", "--format=%H", "--", relative) or ""
    except subprocess.CalledProcessError:
        last_commit = ""
    return {
        "file_path": relative,
        "purpose": category,
        "git_tracking_status": tracking_state(relative),
        "last_git_commit": last_commit,
        "sha256": sha256(path),
        "bytes": path.stat().st_size,
        "protected": str(protected).lower(),
        "relevant_to_closure": str(relevant).lower(),
        "source_relationship": relationship,
        "structural_validation_status": validation_state(relative),
        "approval_state": approval_state(relative),
        "authority_level": authority_for(relative),
    }


def build() -> dict[str, Any]:
    if not (ROOT / ".git").exists():
        raise RuntimeError(f"Git repository not found at {ROOT}")
    sources = collect_sources()
    missing_core = [relative for relative in CORE_PATHS.values() if not (ROOT / relative).is_file()]
    if missing_core:
        raise RuntimeError("Required closure source files are missing: " + ", ".join(missing_core))
    state = derive_state()
    if state["readiness_status"] not in ALLOWED_STATUSES:
        raise RuntimeError("Readiness calculation produced an unsupported status")

    inventory = [baseline_row(relative, protected_source(relative)) for relative in sources]
    inventory_headers = list(inventory[0]) if inventory else []
    write_csv("PHASE_5_BASELINE_INVENTORY.csv", inventory_headers, inventory)
    write_csv("PHASE_5_CONSOLIDATED_EVIDENCE_REGISTER.csv", inventory_headers, inventory)

    requirement_rows = [
        {
            "requirement_id": "P5-MIN-001",
            "authoritative_requirement": "Independent human review of all 200 eligible criterion-level records, with qualifications, conflict screening, prior-participation/exposure attestations, and a frozen valid submission.",
            "source": CORE_PATHS["policy"],
            "mapped_closure_check": "P5-CL-001",
            "mechanical_evidence": f"Reviewer 4 CSV has {state['reviewer4_rows']} rows and {state['reviewer4_unique_ids']} unique IDs; onboarding rows {state['reviewer4_onboarding_rows']}, NOT_VERIFIED {state['reviewer4_unverified_onboarding_rows']}.",
            "human_evidence_required": "Verified identity, qualification, conflicts, prior exposure, independence, acceptance, and an eligible frozen independent review.",
            "status": "BLOCKED",
            "closure_effect": "Not satisfied by structural validity or a separately submitted stream.",
        },
        {
            "requirement_id": "P5-MIN-002",
            "authoritative_requirement": "Accountable human adjudication of PM03-C10/PM-C6, preserving both previous judgments and documenting evidence and decision.",
            "source": CORE_PATHS["policy"],
            "mapped_closure_check": "P5-CL-002",
            "mechanical_evidence": "PM03 preparation package exists; its manifest records formal_decision_entered=false and the decision template is pending.",
            "human_evidence_required": "Authorized adjudicator, source-grounded signed decision, rationale, evidence IDs, and separate research-lead acceptance.",
            "status": "BLOCKED",
            "closure_effect": "No adjudication outcome is inferred or entered by this audit.",
        },
        {
            "requirement_id": "P5-MIN-003",
            "authoritative_requirement": "101 issue-level quarantine dispositions and 34 execution-level disposition records; any recovery separately approved and validated.",
            "source": CORE_PATHS["policy"],
            "mapped_closure_check": "P5-CL-003",
            "mechanical_evidence": f"{state['quarantine_issue_rows']} issue rows / {state['quarantine_execution_rows']} execution rows; human dispositions completed={state['human_quarantine_decisions_completed']}.",
            "human_evidence_required": "Authorized issue and execution decisions, explanations and research-lead acceptance; separately approved validation for any recovery.",
            "status": "BLOCKED",
            "closure_effect": "All quarantined records stay excluded; package readiness is not disposition.",
        },
        {
            "requirement_id": "P5-MIN-004",
            "authoritative_requirement": "Eligible-dataset integrity, final evidence/limitations acceptance, and historical evidence preservation.",
            "source": CORE_PATHS["policy"],
            "mapped_closure_check": "Supporting prerequisite for P5-CL-004",
            "mechanical_evidence": "Existing forensic reports document the eligible/quarantined separation and preliminary limitations; historical completion-audit and Reviewer 4 manifest pins disagree with current bytes.",
            "human_evidence_required": "Research-lead acceptance of the final evidence/limitations record and resolution or explicit approved treatment of provenance exceptions.",
            "status": "PARTIAL_WITH_OPEN_PROVENANCE_EXCEPTION",
            "closure_effect": "Do not amend old outputs or manifests to manufacture a match.",
        },
        {
            "requirement_id": "P5-MIN-005",
            "authoritative_requirement": "Explicit research-lead acceptance of the exact accepted Phase 5 artifacts.",
            "source": CORE_PATHS["policy"],
            "mapped_closure_check": "P5-CL-004 and APR-P5-LEAD-001",
            "mechanical_evidence": "Acceptance form remains blank; approval register records the Phase 5 lead approval as blocked.",
            "human_evidence_required": "Signed/recorded decision, scope, limitations, accountable identity, approval reference, and hashes of accepted artifacts.",
            "status": "BLOCKED",
            "closure_effect": "The provided template is an unsigned preparation aid only.",
        },
    ]
    write_csv("PHASE_5_REQUIREMENTS_EVIDENCE_MATRIX.csv", list(requirement_rows[0]), requirement_rows)

    blocker_rows = [
        {
            "blocker_id": "B-001",
            "requirement_id": "P5-MIN-001",
            "blocker": "Independent reviewer eligibility and genuine independence are not established.",
            "source_evidence": f"{CORE_PATHS['reviewer4_onboarding']} ({state['reviewer4_unverified_onboarding_rows']} NOT_VERIFIED rows); {CORE_PATHS['reviewer4_attestation']}",
            "current_state": "PENDING; structural submission validity does not establish identity, qualification, or independence.",
            "owner": "Research lead / authorized independent reviewer",
            "closure_evidence_needed": "Verified reviewer identity, qualification, conflict/prior-exposure screening, independence, and accepted frozen submission or formally approved methodological deviation.",
        },
        {
            "blocker_id": "B-002",
            "requirement_id": "P5-MIN-002",
            "blocker": "PM03-C10 / PM-C6 formal human adjudication is blank.",
            "source_evidence": CORE_PATHS["pm03_decision"],
            "current_state": "PENDING_AUTHORIZED_HUMAN_ADJUDICATION",
            "owner": "Authorized human adjudicator; research lead acceptance is separate",
            "closure_evidence_needed": "Completed signed source-grounded decision, with evidence references and explicit limitations; separate lead acceptance.",
        },
        {
            "blocker_id": "B-003",
            "requirement_id": "P5-MIN-003",
            "blocker": "101 quarantined issues across 34 executions have no completed human dispositions.",
            "source_evidence": CORE_PATHS["quarantine_register"] + "; " + CORE_PATHS["quarantine_executions"],
            "current_state": "0 issue decisions and 0 execution decisions; all stay quarantined and excluded.",
            "owner": "Authorized adjudicator / research lead",
            "closure_evidence_needed": "Validated human decisions for all 101 issues and 34 executions; separate approval and validation for any proposed recovery.",
        },
        {
            "blocker_id": "B-004",
            "requirement_id": "P5-MIN-004",
            "blocker": "Historical closure manifest hash pins do not match current completion-audit and Reviewer 4 manifest bytes.",
            "source_evidence": "PHASE_5_CLOSURE_PACKAGE_MANIFEST.json; HISTORICAL_HASH_RECONCILIATION.csv",
            "current_state": "UNRESOLVED_PROVENANCE_EXCEPTION; current evidence is recorded, historical pins are preserved.",
            "owner": "Research lead / provenance owner",
            "closure_evidence_needed": "Documented source-of-truth decision or approved exception; no historical manifest rewrite solely to pass validation.",
        },
        {
            "blocker_id": "B-005",
            "requirement_id": "P5-MIN-005",
            "blocker": "Research-lead evidence/limitations acceptance and exact-artifact-bound Phase 5 acceptance are absent.",
            "source_evidence": CORE_PATHS["lead_form"] + "; docs/research_redesign/governance/MASTER_APPROVAL_REGISTER.csv",
            "current_state": "BLANK / BLOCKED",
            "owner": "Accountable research lead",
            "closure_evidence_needed": "After blockers are resolved or formally treated, record permitted decision, reviewed artifact hashes, scope, limitations, identity and approval reference.",
        },
    ]
    write_csv("PHASE_5_BLOCKER_REGISTER.csv", list(blocker_rows[0]), blocker_rows)

    readiness_text = f"""# Phase 5 Final Closure Readiness Audit

**Readiness:** `{state['readiness_status']}`
**Phase 5:** `OPEN`
**Phase 6:** `PREPARATION_ONLY`
**Phase 7:** `UNAUTHORIZED`
**execution_authorized:** `false`

## Determination

Phase 5 is **not ready for closure**. The repository has four pending checklist items and outstanding human requirements. This preparation package does not adjudicate PM03-C10/PM-C6, dispose of quarantined records, verify reviewer independence, accept research limitations, or grant research-lead approval.

The readiness label is derived from the source records, not from package creation or validator success. The separate historical hash exception is recorded below and does not erase the independently verified blockers.

## Source-derived status

- Closure checklist rows: {state['checklist_rows']}; pending: {state['pending_checklist_rows']}.
- Reviewer 4 submission: {state['reviewer4_rows']} rows; {state['reviewer4_unique_ids']} unique IDs. Structural validity is not qualification or independence.
- Reviewer 4 onboarding: {state['reviewer4_onboarding_rows']} checks; {state['reviewer4_unverified_onboarding_rows']} remain `NOT_VERIFIED`.
- PM03-C10/PM-C6: formal decision entered = `{state['pm03_decision_entered']}`.
- Quarantine: {state['quarantine_issue_rows']} issues / {state['quarantine_execution_rows']} executions; completed human decisions reported = {state['human_quarantine_decisions_completed']}; decision fields blank = `{state['quarantine_decision_fields_blank']}`.
- Raw Batch 1 JSONL independently parsed: {state['batch1_records']} records / {state['batch1_unique_execution_ids']} unique IDs; status counts `{state['batch1_status_counts']}`.
- Preliminary paper: `{state['paper_status']}`; claims and limitations remain descriptive, not closure or causal proof.
- Historical manifest discrepancies: {len(state['historical_manifest_discrepancies'])}.

## Mandatory requirements and blockers

See `PHASE_5_REQUIREMENTS_EVIDENCE_MATRIX.csv` and `PHASE_5_BLOCKER_REGISTER.csv`. The controlling minimum-closure policy remains authoritative. Its independent review requirement, PM03 adjudication, issue/execution dispositions, final evidence/limitations acceptance, historical preservation, and exact-artifact-bound research-lead acceptance are not replaced by engineering tests.

## Historical provenance exception

The closure package manifest expects the Phase 5 completion audit at 6,449 bytes / SHA-256 `e5ed00f1864afb4af1a22fe2f800ec6272e5d6c0f9ffc59f067f8e06ff2ab2b2`; current worktree/HEAD bytes are 6,448 bytes / SHA-256 `531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb`. The closure manifest's historical Reviewer 4 manifest pin also differs from the current modified worktree manifest; detailed Git-object/line-ending distinctions are preserved in `governance_reconciliation/HISTORICAL_HASH_RECONCILIATION.csv`. Neither old manifest nor source was rewritten to force a match.

## Other preserved limitations

- H1/H2/H3 are repeated judgments by the same person, not three independent reviewers.
- Reviewer 4's 200-row structural submission does not verify distinct identity, qualification, conflict status, prior exposure, or independence; ten onboarding checks remain unverified and the standalone attestation is blank.
- PM03-C10/PM-C6 remains pending; no AI advisory opinion or reviewer count is ground truth or a majority decision.
- The 101 quarantine issues remain excluded; no human issue or execution disposition is complete.
- Batch 1 retains 64 successes and 2 failures among 66 records; failed records are not imputed.
- The preliminary research paper remains `DRAFT_NOT_PUBLICATION_READY`; claim/evidence coverage is not equivalent to independent validation or closure.
- Phase 6 materials are preparation only; no ground truth is approved or created.

## Package scope and non-actions

The evidence register lists each in-scope source file, its current worktree SHA-256, Git tracking state, category, source relationship, and protection/relevance flags. The baseline is the observed worktree at the beginning of this audit on branch `main`, HEAD `eeb18250f5ab66bf686ee92073cb3928ca2a828e`. Pre-existing modifications and untracked packages are preserved.

No experiment was rerun; no live model or provider call was made; no score or historical output was changed; no quarantined record was restored; no acceptance or human decision was fabricated; no closure tracker or historical manifest was rewritten.

## Human actions still required

1. Research lead verifies reviewer identity, qualifications, conflict screening, prior exposure and independence; accept a valid review or formally approve a documented methodological deviation.
2. Authorized adjudicator completes PM03-C10/PM-C6 and the research lead separately accepts it.
3. Authorized adjudicator records all 101 issue dispositions and 34 execution decisions; any recovery receives separate approval and validation.
4. Resolve or formally accept the provenance exception and review final evidence/limitations.
5. Accountable research lead records a decision bound to exact accepted artifact hashes. Until then, Phase 5 remains `OPEN`.
"""
    (OUT / "PHASE_5_FINAL_CLOSURE_READINESS_REPORT.md").write_text(readiness_text, encoding="utf-8", newline="\n")

    acceptance_package = """# Research-Lead Acceptance Package — Preparation Only

**Status:** NOT SUBMITTED; no research-lead decision is recorded.

This package is a handoff structure, not an acceptance, approval, waiver, adjudication, or closure. The research lead must not sign it until reviewing the unresolved blockers and the exact source artifacts.

## Acceptance preconditions

- Review and resolve or formally treat every blocker in `PHASE_5_BLOCKER_REGISTER.csv`.
- Confirm the five mandatory requirements in `PHASE_5_REQUIREMENTS_EVIDENCE_MATRIX.csv`, including independent-review evidence or an approved methodological deviation.
- Review the Phase 5 report, eligible-data integrity evidence, final limitations, paper claim traceability, and historical-hash exception.
- Preserve the original H1/H2/H3/R4 submissions, model outputs, Batch 1 JSONL and historical manifests.
- Record the hashes of the exact reviewed artifacts in the blank acceptance form. Package validity is not research acceptance.

## Required decision vocabulary

Use the existing form's choices exactly: `ACCEPT`, `ACCEPT_WITH_LIMITATIONS`, `REJECT`, or `DEFER`. Do not create a new outcome or infer consensus. Keep the decision, identity, date, scope, rationale and approval reference blank until an accountable human completes them.

## Exact artifact binding

The acceptance record should identify the accepted Phase 5 report, requirements matrix, evidence register, blocker register, relevant original evidence, adjudication record, disposition register, and limitations record by path and SHA-256. If any accepted artifact changes, record a new explicit review/acceptance rather than reusing a stale hash.

## Current limitations requiring explicit consideration

- Phase 5 is `OPEN`; independent human review remains unverified.
- PM03-C10/PM-C6 remains pending authorized human adjudication.
- The 101 quarantine issues and 34 executions remain pending human disposition and excluded from eligible data.
- Historical completion-audit and Reviewer 4 manifest hash discrepancies remain unresolved governance issues.
- H1/H2/H3 are same-person repeat passes; Reviewer 4 identity and eligibility are not verified.
- Batch 1 has two failed records; the paper is preliminary and not publication-ready.
- Phase 6 remains preparation only; Phase 7 remains unauthorized.

No check-box, signature, name, or decision has been completed on behalf of the research lead.
"""
    (OUT / "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_PACKAGE.md").write_text(acceptance_package, encoding="utf-8", newline="\n")

    acceptance_template = """# Phase 5 Research-Lead Acceptance Record

**Status:** BLANK — for the accountable research lead only.

Do not use this form to waive an unresolved blocker without the formal approval evidence required by the governing policy. This form does not authorize Phase 6 or Phase 7.

## Review confirmations

- [ ] Eligible dataset integrity and source limitations reviewed.
- [ ] H1/H2/H3 same-person repeat-pass limitation acknowledged.
- [ ] Reviewer identity, qualifications, conflicts, prior exposure, and independence verified, or approved methodological deviation attached.
- [ ] PM03-C10/PM-C6 human adjudication completed and preserved; separate acceptance reviewed.
- [ ] All 101 quarantine issue decisions and 34 execution dispositions completed; no unapproved recovery.
- [ ] Historical source preservation and recorded hash discrepancies reviewed.
- [ ] Preliminary paper claims and limitations accepted only within supported scope.
- [ ] Exact accepted artifact paths and SHA-256 hashes attached.

## Decision

- [ ] ACCEPT
- [ ] ACCEPT_WITH_LIMITATIONS
- [ ] REJECT
- [ ] DEFER

Research-lead identity / approved identifier:
Qualification / authority evidence reference:
Decision (one permitted label):
Decision date/time (UTC):
Accepted scope and limitations:
Accepted artifact list and SHA-256 attachment:
Independent-review evidence or approved deviation reference:
PM03-C10/PM-C6 adjudication reference:
101-issue / 34-execution disposition reference:
Provenance exception disposition:
Approval / signature reference:
Notes:
"""
    (OUT / "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_TEMPLATE.md").write_text(acceptance_template, encoding="utf-8", newline="\n")

    rules = """# Readiness Decision Rules

The validator accepts only these three exact values:

- `READY_FOR_RESEARCH_LEAD_ACCEPTANCE`: all mandatory evidence is present, source hashes and governance state validate, the human prerequisites are complete, and a separate research-lead decision is the remaining step. This label is not Phase 5 closure.
- `NOT_READY_BLOCKERS_REMAIN`: source records reliably establish one or more unmet mandatory requirements or pending human decisions.
- `INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS`: source records required to determine readiness are missing, malformed, inconsistent, or fail hash/provenance integrity checks.

Precedence is fail-closed: missing, malformed, or post-baseline-changed required source records make the result indeterminate. A known historical pin mismatch is separately recorded as a blocker when the current source bytes are present, reproducibly hashed, and the unresolved human blockers independently establish non-readiness. Otherwise any unmet mandatory requirement yields not-ready; only a fully evidenced preparation state with no unresolved mandatory blocker can be ready for the research lead. Passing tests or validators never establishes scientific acceptance.
"""
    (OUT / "PHASE_5_READINESS_DECISION_RULES.md").write_text(rules, encoding="utf-8", newline="\n")

    output_hashes = []
    for name in GENERATED_NAMES:
        path = OUT / name
        output_hashes.append({
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
        })
    source_hashes = [
        {
            "path": relative,
            "sha256": sha256(ROOT / relative),
            "bytes": (ROOT / relative).stat().st_size,
            "protected": protected_source(relative),
        }
        for relative in sources
    ]
    manifest = {
        "manifest_type": "PHASE_5_FINAL_CLOSURE_READINESS_AUDIT",
        "manifest_version": "1.0.0",
        "package_status": state["readiness_status"],
        "allowed_readiness_statuses": list(ALLOWED_STATUSES),
        "phase5_status": state["phase_status"]["phase5"],
        "phase6_status": state["phase_status"]["phase6"],
        "phase7_status": state["phase_status"]["phase7"],
        "execution_authorized": state["phase_status"]["execution_authorized"],
        "human_adjudication_performed": False,
        "research_lead_acceptance_recorded": False,
        "historical_outputs_modified": False,
        "provider_calls_performed": False,
        "experiment_runs_performed": False,
        "head_commit": git("rev-parse", "HEAD"),
        "branch": git("branch", "--show-current"),
        "counts": {
            "source_artifacts": len(source_hashes),
            "reviewer4_submission_rows": state["reviewer4_rows"],
            "reviewer4_unverified_onboarding_rows": state["reviewer4_unverified_onboarding_rows"],
            "quarantine_issue_rows": state["quarantine_issue_rows"],
            "quarantine_execution_rows": state["quarantine_execution_rows"],
            "completed_human_quarantine_decisions": state["human_quarantine_decisions_completed"],
            "pending_checklist_rows": state["pending_checklist_rows"],
            "batch1_records": state["batch1_records"],
            "batch1_unique_execution_ids": state["batch1_unique_execution_ids"],
            "batch1_status_counts": state["batch1_status_counts"],
        },
        "historical_provenance_discrepancies": state["historical_manifest_discrepancies"],
        "blockers": state["hard_blockers"],
        "source_artifacts": source_hashes,
        "generated_artifacts": output_hashes,
        "self_hash": "excluded to avoid recursive hashing",
    }
    (OUT / MANIFEST_NAME).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return manifest


if __name__ == "__main__":
    result = build()
    print(json.dumps({
        "status": result["package_status"],
        "source_artifacts": result["counts"]["source_artifacts"],
        "blockers": len(result["blockers"]),
        "manifest": (OUT / MANIFEST_NAME).relative_to(ROOT).as_posix(),
    }, indent=2))
