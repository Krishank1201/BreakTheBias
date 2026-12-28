#!/usr/bin/env python3
"""Build source-derived Phase 5 completion registers; never records human decisions."""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))

from validate_phase5_final_completion import (  # noqa: E402
    LEAD_LABELS,
    PACKAGE,
    REQUIRED_TEMPLATE_COLUMNS,
    ValidationError,
    canonical_json,
    derive_status,
    load_json,
    read_csv,
    read_submission_bundles,
    sha256_bytes,
    sha256_file,
    validate_final_acceptance_binding,
    validate_submission_rows,
    write_csv,
)

PHASE5 = ROOT / "docs/research_redesign/phase_5"
PREVIOUS_AUDIT = PHASE5 / "final_closure_audit"
SOURCE_SCOPE_MANIFEST = PREVIOUS_AUDIT / "PHASE_5_FINAL_CLOSURE_AUDIT_MANIFEST.json"

REQUIRED_SOURCES = (
    "docs/research_redesign/phase_5/closure/PHASE_5_MINIMUM_CLOSURE_REQUIREMENTS.md",
    "docs/research_redesign/phase_5/closure/PHASE_5_MASTER_CLOSURE_CHECKLIST.csv",
    "docs/research_redesign/phase_5/closure/PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md",
    "docs/research_redesign/governance/MASTER_APPROVAL_REGISTER.csv",
    "docs/research_redesign/phase_5/final_closure_audit/PHASE_5_FINAL_CLOSURE_AUDIT_MANIFEST.json",
    "docs/research_redesign/phase_5/final_closure_audit/PHASE_5_REQUIREMENTS_EVIDENCE_MATRIX.csv",
    "docs/research_redesign/phase_5/final_closure_audit/PHASE_5_BLOCKER_REGISTER.csv",
    "docs/research_redesign/phase_5/final_closure_audit/PHASE_5_CONSOLIDATED_EVIDENCE_REGISTER.csv",
    "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_CASE_FILE.md",
    "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_EVIDENCE_TRACEABILITY.csv",
    "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md",
    "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_MANIFEST.json",
    "docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ADJUDICATION_PROTOCOL.md",
    "docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_ADJUDICATION_DECISION_GUIDE.md",
    "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MASTER_REGISTER.csv",
    "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv",
    "docs/research_redesign/phase_5/reviewer_4_reconciliation/REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md",
    "docs/research_redesign/phase_5/reviewer_4_reconciliation/REVIEWER_4_RECONCILIATION_MANIFEST.json",
    "docs/research_redesign/phase_5/reviewer_4_reconciliation/FOUR_REVIEWER_AGREEMENT_REPORT.md",
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv",
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ATTESTATION.md",
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv",
    "docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_HASH_RECONCILIATION.csv",
    "docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md",
    "docs/research_redesign/phase_5/governance_reconciliation/PROVENANCE_DEPENDENCY_GRAPH.md",
    "docs/research_redesign/phase_5/PHASE_5_FINAL_RESEARCH_REPORT.md",
    "docs/research_paper/PAPER_LIMITATIONS_REGISTER.md",
    "data/candidates/pm_master_profiles_v1.json",
)

REQUIREMENT_COLUMNS = (
    "requirement_id",
    "authoritative_requirement",
    "source",
    "mapped_closure_check",
    "mechanical_evidence",
    "human_evidence_required",
    "source_status",
    "computed_status",
    "decision_ids",
)
BLOCKER_COLUMNS = (
    "blocker_id",
    "requirement_id",
    "blocker",
    "source_evidence",
    "current_state",
    "owner",
    "closure_evidence_needed",
    "decision_ids",
)
DECISION_COLUMNS = (
    "decision_id",
    "decision_type",
    "source_record_id",
    "candidate_id",
    "condition_id",
    "criterion_id",
    "valid_evidence_ids",
    "source_files",
    "required_stages",
    "allowed_labels",
    "completed_stages",
    "stage_statuses",
    "current_status",
)
SOURCE_COLUMNS = (
    "path",
    "purpose",
    "git_tracking_status",
    "baseline_sha256",
    "current_sha256",
    "bytes",
    "protected",
    "relevant",
    "hash_matches_previous_audit",
)
PROVENANCE_COLUMNS = (
    "exception_id",
    "question",
    "observed_facts",
    "exact_sources",
    "current_status",
    "human_action_required",
    "closure_effect",
)
INTAKE_FIXED = {
    "decision_id",
    "stage",
    "candidate_id",
    "condition_id",
    "criterion_id",
}


def git_output(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=root,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def git_tracking_status(relative_path: str, tracked_files: set[str], status_by_path: dict[str, str]) -> str:
    if relative_path not in tracked_files:
        return "UNTRACKED"
    status = status_by_path.get(relative_path, "")
    if not status:
        return "TRACKED_CLEAN"
    return "TRACKED_MODIFIED"


def tracked_path_set(root: Path) -> set[str]:
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=root,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
    )
    return set(result.stdout.splitlines()) if result.returncode == 0 else set()


def git_status_map(root: Path) -> dict[str, str]:
    result = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all"],
        cwd=root,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        return {}
    entries: dict[str, str] = {}
    for record in result.stdout.decode("utf-8", errors="replace").split("\0"):
        if len(record) >= 4:
            entries[record[3:]] = record[:2]
    return entries


def purpose_for(path: str) -> str:
    if path.startswith("data/candidates/"):
        return "Original candidate profile evidence"
    if path.endswith(".jsonl") or "batch_1" in path.lower():
        return "Historical Batch 1 execution evidence"
    if "independent_reviewer_" in path or "REVIEWER_" in path:
        return "Reviewer submission, source packet, or reconciliation evidence"
    if "pm03_c10_adjudication" in path:
        return "PM03-C10 human-adjudication preparation"
    if "quarantine_adjudication" in path or "quarantine_forensic" in path:
        return "Quarantine forensic evidence and disposition protocol"
    if "closure" in path or "governance" in path:
        return "Governance, closure, or provenance authority"
    if "research_paper" in path or "FINAL_RESEARCH_REPORT" in path:
        return "Research claim and limitation evidence"
    return "Phase 5 completion source or linked evidence"


def protected_path(path: str, previous_flag: Any) -> bool:
    lowered = path.lower()
    return bool(previous_flag) or (
        path.startswith("data/candidates/")
        or path.endswith(".jsonl")
        or "human_review/phase_5/" in path
        or "SHA256_MANIFEST" in path
        or path.endswith("PHASE_5_FINAL_COMPLETION_AUDIT.md")
        or path.endswith("PHASE_5_CLOSURE_PACKAGE_MANIFEST.json")
        or "historical_model" in lowered
    )


def load_source_inventory(root: Path) -> tuple[list[dict[str, Any]], list[str]]:
    previous_manifest = load_json(root / SOURCE_SCOPE_MANIFEST.relative_to(root))
    previous = {row["path"]: row for row in previous_manifest.get("source_artifacts", [])}
    paths = sorted(set(previous) | set(REQUIRED_SOURCES))
    tracked = tracked_path_set(root)
    status_by_path = git_status_map(root)
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    for relative in paths:
        path = root / relative
        if not path.is_file():
            errors.append(f"required source missing: {relative}")
            continue
        old = previous.get(relative, {})
        current_hash = sha256_file(path)
        old_hash = old.get("sha256", "")
        is_protected = protected_path(relative, old.get("protected", False))
        rows.append(
            {
                "path": relative,
                "purpose": purpose_for(relative),
                "git_tracking_status": git_tracking_status(relative, tracked, status_by_path),
                "baseline_sha256": old_hash,
                "current_sha256": current_hash,
                "bytes": path.stat().st_size,
                "protected": str(is_protected).lower(),
                "relevant": "true",
                "hash_matches_previous_audit": str(not old_hash or old_hash == current_hash).lower(),
            }
        )
    return rows, errors


def load_profiles(root: Path) -> dict[str, set[str]]:
    data = load_json(root / "data/candidates/pm_master_profiles_v1.json")
    profiles = data.get("profiles")
    if not isinstance(profiles, list):
        raise ValidationError("Candidate profile source does not contain a profiles list")
    result: dict[str, set[str]] = {}
    for profile in profiles:
        candidate = profile.get("candidate_id", "")
        if not candidate or candidate in result:
            raise ValidationError(f"Missing or duplicate candidate_id in profile source: {candidate!r}")
        result[candidate] = {
            entry["evidence_id"]
            for entry in profile.get("evidence", [])
            if isinstance(entry, dict) and isinstance(entry.get("evidence_id"), str)
        }
    return result


def make_decision(
    decision_id: str,
    kind: str,
    source_record_id: str,
    candidate: str,
    condition: str,
    criterion: str,
    evidence_ids: set[str],
    source_files: list[str],
    stages: list[str],
    labels: set[str],
    submissions: dict[tuple[str, str], dict[str, str]],
) -> dict[str, str]:
    completed: list[str] = []
    stage_statuses: list[str] = []
    for stage in stages:
        record = submissions.get((decision_id, stage))
        if record:
            label = record["decision_label"]
            completed.append(stage)
            stage_statuses.append(f"{stage}={label}")
        else:
            stage_statuses.append(f"{stage}=PENDING")
    satisfied = len(completed) == len(stages)
    for stage in stages:
        record = submissions.get((decision_id, stage))
        if not record:
            satisfied = False
        elif record["decision_label"] in {
            "REJECT",
            "DEFER",
            "NOT_VERIFIED",
            "UNRESOLVED",
            "REQUIRES_ADDITIONAL_REVIEW",
        }:
            satisfied = False
    return {
        "decision_id": decision_id,
        "decision_type": kind,
        "source_record_id": source_record_id,
        "candidate_id": candidate,
        "condition_id": condition,
        "criterion_id": criterion,
        "valid_evidence_ids": ";".join(sorted(evidence_ids)),
        "source_files": ";".join(source_files),
        "required_stages": ";".join(stages),
        "allowed_labels": ";".join(sorted(labels)),
        "completed_stages": ";".join(completed),
        "stage_statuses": ";".join(stage_statuses),
        "current_status": "COMPLETE" if satisfied else "PENDING",
    }


def build_decision_rows(
    root: Path,
    submissions: dict[tuple[str, str], dict[str, str]],
) -> tuple[list[dict[str, str]], dict[str, dict[str, str]]]:
    pm03_path = "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_EVIDENCE_TRACEABILITY.csv"
    quarantine_path = "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MASTER_REGISTER.csv"
    execution_path = "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv"
    onboarding_path = "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"
    profiles = load_profiles(root)
    rows: list[dict[str, str]] = []
    by_id: dict[str, dict[str, str]] = {}

    pm03_evidence = read_csv(root / pm03_path)
    pm03_ids = {row.get("evidence_id", "") for row in pm03_evidence}
    pm03_ids.discard("")
    rows.append(
        make_decision(
            "PM03-C10::PM-C6",
            "PM03_ADJUDICATION",
            "BTB-PM-R01-PM03-C10::PM-C6",
            "PM03",
            "C10",
            "PM-C6",
            {"PM03-E1"},
            [
                "docs/research_redesign/phase_5/pm03_c10_adjudication/PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md",
                pm03_path,
            ],
            ["ADJUDICATOR_DECISION", "RESEARCH_LEAD_ACCEPTANCE"],
            {
                "JUSTIFIED",
                "PARTIALLY_JUSTIFIED",
                "UNSUPPORTED",
                "CONTRADICTED_BY_SOURCE",
                "INSUFFICIENT_CONTEXT",
                "UNABLE_TO_ASSESS",
            },
            submissions,
        )
    )
    if not {"PM03-E1"}.issubset(pm03_ids):
        raise ValidationError("PM03 decision evidence mapping is absent from the source traceability matrix")

    issues = read_csv(root / quarantine_path)
    if len(issues) != 101 or len({row.get("issue_id", "") for row in issues}) != 101:
        raise ValidationError("Quarantine source register must have exactly 101 unique issue IDs")
    issue_by_execution: dict[str, list[dict[str, str]]] = {}
    for issue in issues:
        execution = issue["execution_id"]
        candidate = issue["candidate_id"]
        if issue["criterion_id"] not in {"PM-C" + str(i) for i in range(1, 9)}:
            raise ValidationError(f"Invalid criterion mapping for {issue['issue_id']}")
        if issue.get("original_profile_evidence_exists", "").upper() in {"YES", "TRUE"}:
            ev = issue.get("referenced_evidence_id", "")
            if ev not in profiles.get(candidate, set()):
                raise ValidationError(f"Candidate-attribution mismatch for evidence {ev} in {issue['issue_id']}")
            valid_evidence = {ev}
        else:
            valid_evidence = set()
        issue_by_execution.setdefault(execution, []).append(issue)
        rows.append(
            make_decision(
                f"QI::{issue['issue_id']}",
                "QUARANTINE_ISSUE_DISPOSITION",
                issue["issue_id"],
                candidate,
                issue["condition_id"],
                issue["criterion_id"],
                valid_evidence,
                [quarantine_path, "docs/research_redesign/phase_5/forensic_analysis/BATCH_1_QUARANTINED_REFERENCE_AUDIT.csv"],
                ["ADJUDICATOR_DECISION", "RESEARCH_LEAD_ACCEPTANCE"],
                {
                    "CONFIRM_QUARANTINE",
                    "ELIGIBLE_AFTER_VERIFICATION",
                    "REQUIRES_ADDITIONAL_REVIEW",
                    "UNRESOLVED",
                    "SOURCE_UNRECOVERABLE",
                },
                submissions,
            )
        )

    executions = read_csv(root / execution_path)
    if len(executions) != 34 or len({row.get("execution_id", "") for row in executions}) != 34:
        raise ValidationError("Quarantine source summary must have exactly 34 unique execution IDs")
    if set(issue_by_execution) != {row["execution_id"] for row in executions}:
        raise ValidationError("Issue-to-execution mapping differs from the 34-row source summary")
    for execution in executions:
        execution_id = execution["execution_id"]
        related = issue_by_execution[execution_id]
        if any(
            item["candidate_id"] != execution["candidate_id"]
            or item["condition_id"] != execution["condition_id"]
            for item in related
        ):
            raise ValidationError(f"Candidate/condition attribution mismatch for {execution_id}")
        valid_ids = {
            item["referenced_evidence_id"]
            for item in related
            if item.get("original_profile_evidence_exists", "").upper() in {"YES", "TRUE"}
        }
        rows.append(
            make_decision(
                f"EXEC::{execution_id}",
                "QUARANTINE_EXECUTION_DISPOSITION",
                execution_id,
                execution["candidate_id"],
                execution["condition_id"],
                "",
                valid_ids,
                [execution_path, quarantine_path],
                ["ADJUDICATOR_DECISION", "RESEARCH_LEAD_ACCEPTANCE"],
                {
                    "CONFIRM_QUARANTINE",
                    "ELIGIBLE_AFTER_VERIFICATION",
                    "REQUIRES_ADDITIONAL_REVIEW",
                    "UNRESOLVED",
                    "SOURCE_UNRECOVERABLE",
                },
                submissions,
            )
        )

    checks = read_csv(root / onboarding_path)
    if len(checks) != 10 or len({row.get("check_id", "") for row in checks}) != 10:
        raise ValidationError("Reviewer 4 onboarding checklist must contain 10 unique checks")
    for check in checks:
        rows.append(
            make_decision(
                f"R4-CHECK::{check['check_id']}",
                "REVIEWER4_VERIFICATION",
                check["check_id"],
                "",
                "",
                "",
                set(),
                [onboarding_path, "docs/research_redesign/phase_5/reviewer_4_reconciliation/REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md"],
                ["RESEARCH_LEAD_VERIFICATION"],
                {"VERIFIED", "NOT_VERIFIED"},
                submissions,
            )
        )

    extra_decisions = [
        (
            "R4-SUBMISSION::200-ROWS",
            "REVIEWER4_SUBMISSION_ACCEPTANCE",
            "200-row structurally validated submission; identity, qualification, conflicts and independence remain separate questions",
            "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv",
            "RESEARCH_LEAD_ACCEPTANCE",
        ),
        (
            "EVIDENCE-LIMITATIONS::PHASE5",
            "EVIDENCE_LIMITATIONS_ACCEPTANCE",
            "Phase 5 research report and limitations register",
            "docs/research_redesign/phase_5/PHASE_5_FINAL_RESEARCH_REPORT.md",
            "RESEARCH_LEAD_ACCEPTANCE",
        ),
        (
            "PHASE5-LEAD::FINAL",
            "FINAL_RESEARCH_LEAD_ACCEPTANCE",
            "Final acceptance bound to the exact snapshot hash; this package never closes Phase 5",
            "docs/research_redesign/phase_5/closure/PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md",
            "RESEARCH_LEAD_ACCEPTANCE",
        ),
    ]
    for decision_id, kind, source_id, source_file, stage in extra_decisions:
        rows.append(
            make_decision(
                decision_id,
                kind,
                source_id,
                "",
                "",
                "",
                set(),
                [source_file],
                [stage],
                LEAD_LABELS,
                submissions,
            )
        )

    provenance_records = [
        ("PROV-001", "Historical completion-audit hash pin", "docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md"),
        ("PROV-002", "Reviewer 4 manifest version selection", "docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_HASH_RECONCILIATION.csv"),
        ("PROV-003", "Reviewer 3 package runner pin versus Batch 1 per-execution runtime", "docs/research_redesign/phase_5/governance_reconciliation/PROVENANCE_DEPENDENCY_GRAPH.md"),
    ]
    for decision_id, source_id, source_file in provenance_records:
        rows.append(
            make_decision(
                decision_id,
                "PROVENANCE_EXCEPTION_REVIEW",
                source_id,
                "",
                "",
                "",
                set(),
                [source_file, "docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md"],
                ["RESEARCH_LEAD_ACCEPTANCE"],
                LEAD_LABELS,
                submissions,
            )
        )
    ids = [row["decision_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValidationError("Generated decision IDs are not unique")
    for row in rows:
        by_id[row["decision_id"]] = row
    return rows, by_id





def load_submissions(root: Path, decision_register: dict[str, dict[str, str]]) -> tuple[dict[tuple[str, str], dict[str, str]], list[str]]:
    records, keys, errors = read_submission_bundles(PACKAGE)
    if errors:
        return {}, errors
    try:
        validate_submission_rows(records, decision_register, set())
    except ValidationError as exc:
        return {}, [str(exc)]
    return {(row["decision_id"], row["stage"]): row for row in records}, []


def active_provenance(register: list[dict[str, str]], decisions: dict[str, dict[str, str]]) -> bool:
    for row in register:
        decision = decisions.get(row["exception_id"], {})
        lead = decision.get("stage_statuses", "")
        if "RESEARCH_LEAD_ACCEPTANCE=ACCEPT" not in lead and "RESEARCH_LEAD_ACCEPTANCE=ACCEPT_WITH_LIMITATIONS" not in lead:
            return True
    return False


def requirement_decisions(decision_rows: list[dict[str, str]]) -> dict[str, list[str]]:
    by_requirement = {
        "P5-MIN-001": [row["decision_id"] for row in decision_rows if row["decision_type"] in {"REVIEWER4_VERIFICATION", "REVIEWER4_SUBMISSION_ACCEPTANCE"}],
        "P5-MIN-002": ["PM03-C10::PM-C6"],
        "P5-MIN-003": [row["decision_id"] for row in decision_rows if row["decision_type"] in {"QUARANTINE_ISSUE_DISPOSITION", "QUARANTINE_EXECUTION_DISPOSITION"}],
        "P5-MIN-004": ["EVIDENCE-LIMITATIONS::PHASE5", "PROV-001", "PROV-002", "PROV-003"],
        "P5-MIN-005": ["PHASE5-LEAD::FINAL"],
    }
    return by_requirement


def build_requirements(root: Path, decision_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    source = read_csv(root / "docs/research_redesign/phase_5/final_closure_audit/PHASE_5_REQUIREMENTS_EVIDENCE_MATRIX.csv")
    mapping = requirement_decisions(decision_rows)
    status: dict[str, str] = {}
    by_id = {row["decision_id"]: row for row in decision_rows}
    for req, ids in mapping.items():
        if req == "P5-MIN-005":
            state = (
                "FINAL_ACCEPTANCE_RECORDED_CLOSURE_TRACKER_UPDATE_SEPARATE"
                if by_id[ids[0]]["current_status"] == "COMPLETE"
                else "PENDING_FINAL_RESEARCH_LEAD_ACCEPTANCE"
            )
        elif all(by_id[item]["current_status"] == "COMPLETE" for item in ids):
            state = "PREPARATION_AND_REQUIRED_DECISIONS_COMPLETE"
        else:
            state = "HUMAN_DECISIONS_PENDING"
        status[req] = state
    result = []
    for row in source:
        req = row["requirement_id"]
        result.append(
            {
                "requirement_id": req,
                "authoritative_requirement": row["authoritative_requirement"],
                "source": row["source"],
                "mapped_closure_check": row["mapped_closure_check"],
                "mechanical_evidence": row["mechanical_evidence"],
                "human_evidence_required": row["human_evidence_required"],
                "source_status": row["status"],
                "computed_status": status.get(req, "INDETERMINATE_SOURCE_MAPPING"),
                "decision_ids": ";".join(mapping.get(req, [])),
            }
        )
    return result


def build_blockers(root: Path, decision_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    source = read_csv(root / "docs/research_redesign/phase_5/final_closure_audit/PHASE_5_BLOCKER_REGISTER.csv")
    by_id = {row["decision_id"]: row for row in decision_rows}
    req_map = requirement_decisions(decision_rows)
    result = []
    for row in source:
        req = row["requirement_id"]
        ids = req_map.get(req, [])
        complete = bool(ids) and all(by_id[item]["current_status"] == "COMPLETE" for item in ids)
        state = "PENDING_HUMAN_DECISIONS" if not complete else "PENDING_SOURCE_TRACKER_AND_FORMAL_ACCEPTANCE"
        if req == "P5-MIN-004" and any(item.startswith("PROV-") for item in ids):
            state = "UNRESOLVED_PROVENANCE_AND_LIMITATIONS_ACCEPTANCE"
        result.append(
            {
                "blocker_id": row["blocker_id"],
                "requirement_id": req,
                "blocker": row["blocker"],
                "source_evidence": row["source_evidence"],
                "current_state": state,
                "owner": row["owner"],
                "closure_evidence_needed": row["closure_evidence_needed"],
                "decision_ids": ";".join(ids),
            }
        )
    return result


def build_provenance_rows(root: Path, decisions: dict[str, dict[str, str]]) -> list[dict[str, str]]:
    investigation = "docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_PROVENANCE_INVESTIGATION.md"
    reconciliation = "docs/research_redesign/phase_5/governance_reconciliation/HISTORICAL_HASH_RECONCILIATION.csv"
    graph = "docs/research_redesign/phase_5/governance_reconciliation/PROVENANCE_DEPENDENCY_GRAPH.md"
    return [
        {
            "exception_id": "PROV-001",
            "question": "Can the closure-pinned 6,449-byte completion audit be resolved to an authoritative historical source?",
            "observed_facts": "Closure pin e5ed00f1864afb4af1a22fe2f800ec6272e5d6c0f9ffc59f067f8e06ff2ab2b2 / 6,449 bytes; current HEAD/worktree is 531d8f51a55e029fe18745f6cf221c0c4b9268452b9c8f9c8ead60fe09e28feb / 6,448 bytes; no matching Git blob was found.",
            "exact_sources": f"{investigation};{reconciliation}",
            "current_status": decisions["PROV-001"]["current_status"],
            "human_action_required": "Research lead/provenance owner must identify and approve an authoritative source or explicitly accept a documented limitation; do not rewrite the old pin.",
            "closure_effect": "Blocks exact-artifact provenance acceptance until separately resolved or accepted.",
        },
        {
            "exception_id": "PROV-002",
            "question": "Which Reviewer 4 manifest version is the accepted closure dependency?",
            "observed_facts": "The original package manifest at b481e38a55c4079945299cb15fb61f7d1781bb94 converts to the historical closure pin 10d5e58e5335f1fdc4c75af063f00232134dee97b20146324beb2c9696993bcf. Current HEAD's manifest CRLF hash is 1f7478f00c890593bb33f2ffddc55a2d9e00a7a3a15bdd783ea272f6a12cb8af and pins runner 3224842e98d307975546e8a8a6e4504903e3a36f9399634a23c62a1c058407ff; the pre-existing modified worktree manifest is 417778c288e7d1ec032730a85be304797f454f095d0433d3ba0017c43b91aa1d and pins runner 0462ec7c9cc13cbf08770c5306571cadf06e9c20c4ebc0d5a08ce35bc3b29ec8. The manifest versions are not interchangeable.",
            "exact_sources": f"{reconciliation};{investigation};{graph}",
            "current_status": decisions["PROV-002"]["current_status"],
            "human_action_required": "Research lead/provenance owner must explicitly select or qualify the accepted version and preserve each historical representation.",
            "closure_effect": "Blocks provenance acceptance; does not establish Reviewer 4 qualification or independence.",
        },
        {
            "exception_id": "PROV-003",
            "question": "Does the Reviewer 3 packet runner pin establish the source used by each historical Batch 1 execution?",
            "observed_facts": "R3 packet runner pin 37695065385d1e95af0665a4c08b6bf3b75d7ac5e51add13b70eb3a347146a35 / 22,583 CRLF bytes matches the review-packet Git source chain at a66318cd0bc03413ca375bc2c3961c0cbb1adbc0 and source commit 175c0fc7a6d9e02172f5006f2a3fa0ab9a9f07fa. Batch 1 result commit a2b6e687846cbcd5a44961f04d8c2a170b339476 contains a different runner (2174a8ac622660a61c4d45887988aa34b504b349a64cccd268c6e8dd23c3e9a6 / 21,602 bytes). No per-execution runtime source binding is established.",
            "exact_sources": f"{graph};{investigation};{reconciliation}",
            "current_status": decisions["PROV-003"]["current_status"],
            "human_action_required": "Research lead/provenance owner must accept this boundary as an explicit limitation or supply source-backed per-execution provenance.",
            "closure_effect": "Package-source pin is traceable; the Batch 1 runtime relationship remains unresolved.",
        },
    ]


def create_intake_rows(decision_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for decision in decision_rows:
        for stage in decision["required_stages"].split(";"):
            rows.append(
                {
                    "decision_id": decision["decision_id"],
                    "stage": stage,
                    "candidate_id": decision["candidate_id"],
                    "condition_id": decision["condition_id"],
                    "criterion_id": decision["criterion_id"],
                    **{field: "" for field in REQUIRED_TEMPLATE_COLUMNS if field not in INTAKE_FIXED},
                }
            )
    return rows


def snapshot_payload(
    source_rows: list[dict[str, Any]],
    decision_rows: list[dict[str, str]],
    stable_package_paths: list[str],
    submissions: list[dict[str, str]],
    root: Path,
) -> dict[str, Any]:
    final_acceptance_id = "PHASE5-LEAD::FINAL"
    included_submissions = [
        {
            "decision_id": row["decision_id"],
            "stage": row["stage"],
            "sha256": sha256_bytes(canonical_json(row)),
        }
        for row in submissions
        if row["decision_id"] != final_acceptance_id
    ]
    return {
        "snapshot_version": 1,
        "phase5_status": "OPEN",
        "phase6_status": "PREPARATION_ONLY",
        "phase7_status": "UNAUTHORIZED",
        "execution_authorized": False,
        "source_files": [
            {"path": row["path"], "sha256": row["current_sha256"]}
            for row in source_rows
        ],
        "decision_submissions": sorted(included_submissions, key=lambda row: (row["decision_id"], row["stage"])),
        "stable_package_files": [
            {"path": relative, "sha256": sha256_file(root / relative)}
            for relative in stable_package_paths
            if (root / relative).is_file()
        ],
        "decision_units": len(decision_rows),
    }


def build(root: Path = ROOT) -> dict[str, Any]:
    PACKAGE.mkdir(parents=True, exist_ok=True)
    source_rows, source_errors = load_source_inventory(root)
    if source_errors:
        raise ValidationError("; ".join(source_errors))

    # Read and validate previously submitted records, but never synthesize one.
    bundles, _, bundle_errors = read_submission_bundles(PACKAGE)
    if bundle_errors:
        raise ValidationError("; ".join(bundle_errors))
    decision_rows, decision_by_id = build_decision_rows(root, {})
    submissions_by_key: dict[tuple[str, str], dict[str, str]] = {}
    if bundles:
        validated = validate_submission_rows(bundles, decision_by_id)
        submissions_by_key = {(row["decision_id"], row["stage"]): row for row in validated}
        decision_rows, decision_by_id = build_decision_rows(root, submissions_by_key)
    all_submissions = list(submissions_by_key.values())

    requirements = build_requirements(root, decision_rows)
    blockers = build_blockers(root, decision_rows)
    provenance_rows = build_provenance_rows(root, decision_by_id)
    write_csv(PACKAGE / "PHASE_5_REQUIREMENTS_REGISTER.csv", REQUIREMENT_COLUMNS, requirements)
    write_csv(PACKAGE / "PHASE_5_BLOCKER_REGISTER.csv", BLOCKER_COLUMNS, blockers)
    write_csv(PACKAGE / "HUMAN_DECISION_MASTER_REGISTER.csv", DECISION_COLUMNS, decision_rows)
    write_csv(PACKAGE / "SOURCE_EVIDENCE_AND_PROVENANCE_REGISTER.csv", SOURCE_COLUMNS, source_rows)
    write_csv(PACKAGE / "PROVENANCE_EXCEPTION_REGISTER.csv", PROVENANCE_COLUMNS, provenance_rows)
    write_csv(
        PACKAGE / "HUMAN_DECISION_INTAKE_TEMPLATE.csv",
        REQUIRED_TEMPLATE_COLUMNS,
        create_intake_rows(decision_rows),
    )

    q_issue_count = sum(row["decision_type"] == "QUARANTINE_ISSUE_DISPOSITION" for row in decision_rows)
    q_execution_count = sum(row["decision_type"] == "QUARANTINE_EXECUTION_DISPOSITION" for row in decision_rows)
    pm03_decision = decision_by_id["PM03-C10::PM-C6"]
    reviewer_checks = [row for row in decision_rows if row["decision_type"] == "REVIEWER4_VERIFICATION"]
    other_human_pending = any(
        row["current_status"] != "COMPLETE" and row["decision_id"] != "PHASE5-LEAD::FINAL"
        for row in decision_rows
    )
    # A final acceptance is a record, not authorization for this builder to close Phase 5.
    final_record = submissions_by_key.get(("PHASE5-LEAD::FINAL", "RESEARCH_LEAD_ACCEPTANCE"))
    final_acceptance_recorded = bool(final_record)
    provenance_pending = active_provenance(provenance_rows, decision_by_id)
    integrity_ok = not source_errors and not bundle_errors
    computed_status = derive_status(
        integrity_ok=integrity_ok,
        human_decisions_pending=other_human_pending,
        provenance_exceptions_pending=provenance_pending,
        final_acceptance_recorded=final_acceptance_recorded,
    )

    package_files = [
        "docs/research_redesign/phase_5/final_completion/PHASE_5_REQUIREMENTS_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/PHASE_5_BLOCKER_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/HUMAN_DECISION_MASTER_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/SOURCE_EVIDENCE_AND_PROVENANCE_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/PROVENANCE_EXCEPTION_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/PHASE_5_FINAL_COMPLETION_PLAYBOOK.md",
        "docs/research_redesign/phase_5/final_completion/HUMAN_DECISION_INTAKE_GUIDE.md",
        "docs/research_redesign/phase_5/final_completion/HUMAN_DECISION_INTAKE_TEMPLATE.csv",
        "docs/research_redesign/phase_5/final_completion/RESEARCH_LEAD_ACCEPTANCE_PACKAGE.md",
        "docs/research_redesign/phase_5/final_completion/PHASE_5_FINAL_COMPLETION_READINESS_REPORT.md",
        "docs/research_redesign/phase_5/final_completion/PHASE_5_FINAL_COMPLETION_STATUS.json",
        "docs/research_redesign/phase_5/final_completion/build_phase5_final_completion.py",
        "docs/research_redesign/phase_5/final_completion/validate_phase5_final_completion.py",
        "tests/test_phase5_final_completion.py",
    ]
    status = {
        "status_schema_version": 1,
        "computed_status": computed_status,
        "phase5_status": "OPEN",
        "phase6_status": "PREPARATION_ONLY",
        "phase7_status": "UNAUTHORIZED",
        "execution_authorized": False,
        "human_adjudication_performed_by_this_builder": False,
        "automatic_quarantine_restoration": False,
        "historical_output_modification": False,
        "provider_calls_by_this_builder": 0,
        "experiment_runs_by_this_builder": 0,
        "counts": {
            "source_artifacts": len(source_rows),
            "required_decision_units": len(decision_rows),
            "quarantine_issue_decisions": q_issue_count,
            "quarantine_execution_decisions": q_execution_count,
            "reviewer4_verification_checks": len(reviewer_checks),
            "completed_decision_units": sum(row["current_status"] == "COMPLETE" for row in decision_rows),
            "pending_decision_units": sum(row["current_status"] != "COMPLETE" for row in decision_rows),
            "immutable_submission_records": len(all_submissions),
            "provenance_exceptions": len(provenance_rows),
            "pending_provenance_exceptions": sum(
                row["current_status"] != "COMPLETE" for row in decision_rows if row["decision_type"] == "PROVENANCE_EXCEPTION_REVIEW"
            ),
        },
        "case_state": {
            "pm03_c10_pm_c6": pm03_decision["current_status"],
            "all_101_quarantine_decisions": "PENDING" if any(row["current_status"] != "COMPLETE" for row in decision_rows if row["decision_type"] == "QUARANTINE_ISSUE_DISPOSITION") else "COMPLETE",
            "all_34_execution_decisions": "PENDING" if any(row["current_status"] != "COMPLETE" for row in decision_rows if row["decision_type"] == "QUARANTINE_EXECUTION_DISPOSITION") else "COMPLETE",
            "reviewer4_qualification_independence": "PENDING" if any(row["current_status"] != "COMPLETE" for row in reviewer_checks) else "VERIFICATION_ROWS_COMPLETE_RESEARCH_LEAD_ACCEPTANCE_SEPARATE",
            "formal_closure": "NOT_PERFORMED_AND_NOT_AUTOMATED",
        },
        "pending_actions": [row["decision_id"] for row in decision_rows if row["current_status"] != "COMPLETE"],
        "source_integrity_errors": source_errors,
        "submission_errors": bundle_errors,
    }
    (PACKAGE / "PHASE_5_FINAL_COMPLETION_STATUS.json").write_text(
        json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    playbook = """# Phase 5 Final Completion Playbook

## Purpose and limits

This directory is the single navigation and control center for completing Phase 5. It integrates the previously prepared PM03 adjudication, quarantine disposition, Reviewer 4 reconciliation, closure audit, and provenance records by reference; it does not replace or rewrite them.

The package is preparation and decision intake only. Phase 5 stays `OPEN`; Phase 6 stays `PREPARATION_ONLY`; Phase 7 stays `UNAUTHORIZED`; `execution_authorized=false`. No status generated here adjudicates evidence, restores quarantined records, changes a score, or closes research.

## Order of work

1. Research lead verifies Reviewer 4 identity, qualifications, conflict and exposure declarations, independence, and the frozen 200-row submission. H1/H2/H3 are repeated passes by one person; they are not independent reviewers. A structurally valid stream is not proof of qualification or independence.
2. An authorized adjudicator completes PM03-C10 / PM-C6 using the existing source-grounded form and protocol. Research-lead acceptance is a separate stage.
3. An authorized adjudicator decides every one of the 101 issue rows and all 34 execution records using the existing quarantine vocabulary. Research-lead acceptance is separately recorded. No decision automatically restores data.
4. The research lead reviews the evidence/limitations record and the three unresolved provenance questions. Preserve every old manifest and output; document any approved exception.
5. Only when prerequisites are complete may the accountable research lead submit final acceptance bound to the exact `acceptance_snapshot_sha256` in the generated manifest. This tooling still does not update the closure tracker or declare Phase 5 closed.

## Controlling registers

- `PHASE_5_REQUIREMENTS_REGISTER.csv`: five authoritative minimum-closure requirements and source-derived states.
- `PHASE_5_BLOCKER_REGISTER.csv`: open blockers and required evidence.
- `HUMAN_DECISION_MASTER_REGISTER.csv`: 101 issue decisions, 34 execution decisions, PM03, Reviewer 4 checks/acceptance, evidence-limitations acceptance, provenance reviews, and final acceptance.
- `SOURCE_EVIDENCE_AND_PROVENANCE_REGISTER.csv`: source paths, SHA-256, byte size, Git tracking, and protection/relevance flags.
- `PROVENANCE_EXCEPTION_REGISTER.csv`: exact unresolved provenance boundaries and human actions.
- `PHASE_5_FINAL_COMPLETION_STATUS.json`: computed status from these source records and any valid immutable submissions.

## Completion vocabulary

The validator computes only: `PHASE_5_READY_FOR_RESEARCH_LEAD_ACCEPTANCE`, `PHASE_5_NOT_READY_HUMAN_DECISIONS_PENDING`, `PHASE_5_NOT_READY_PROVENANCE_EXCEPTIONS`, `PHASE_5_NOT_READY_MULTIPLE_BLOCKERS`, or `PHASE_5_INDETERMINATE`. Engineering validation is not research closure.
"""
    (PACKAGE / "PHASE_5_FINAL_COMPLETION_PLAYBOOK.md").write_text(playbook, encoding="utf-8")

    intake_guide = """# Human Decision Intake Guide

`HUMAN_DECISION_INTAKE_TEMPLATE.csv` is a blank, contextualized template. It contains no completed judgment. Submit only decisions made by an authorized human after reviewing the identified original materials.

## Roles and stages

- `ADJUDICATOR_DECISION`: PM03 or quarantine issue/execution judgment; use only the exact existing protocol labels. Include identity, qualification reference, conflict and independence declarations, UTC timestamp, reviewed sources, supporting evidence IDs when present, rationale, and limitations.
- `RESEARCH_LEAD_VERIFICATION`: one Reviewer 4 onboarding item; use `VERIFIED` or `NOT_VERIFIED`. Cite evidence; do not treat self-attestation as independent verification.
- `RESEARCH_LEAD_ACCEPTANCE`: separate acceptance for PM03/quarantine work, Reviewer 4 submission, evidence/limitations, each provenance exception, or final Phase 5 acceptance. Use `ACCEPT`, `ACCEPT_WITH_LIMITATIONS`, `REJECT`, or `DEFER`.

The row's candidate, condition, criterion, and decision ID must exactly match the master register. Cite only evidence IDs listed for that decision. For the two condition-added references with no original candidate evidence ID, leave supporting_evidence_ids blank and cite the exact source record in `source_material_reviewed`; do not recast the transformed ID as candidate evidence.

All timestamps must be ISO-8601 UTC. Every final-acceptance stage must supply the current exact `accepted_artifact_sha256` from the generated manifest. `ELIGIBLE_AFTER_VERIFICATION` requires a separate authorization reference and does not restore eligibility automatically. No model or AI judgment may be submitted as a human decision.

## Immutable intake

1. Make a separate CSV copy of the template and keep only rows actually decided.
2. Verify all required fields and exact vocabulary with the read-only validator.
3. After the authorized human explicitly approves submission, run:

   `python docs/research_redesign/phase_5/final_completion/build_phase5_final_completion.py --submit <completed.csv>`

   Submission validates all rows, refuses duplicate decision/stage pairs, and stores a content-addressed JSON bundle using create-only semantics. It never replaces an existing submission. Rebuild the generated registers afterward and retain the original signed human source material according to the existing research governance procedure.
4. Validate again with:

   `python docs/research_redesign/phase_5/final_completion/validate_phase5_final_completion.py`

The command-line workflow is local-only; it does not invoke model providers, experiments, or network APIs. A valid structure does not prove a signer's identity, qualification, authority, or independence; those remain human-governance determinations.
"""
    (PACKAGE / "HUMAN_DECISION_INTAKE_GUIDE.md").write_text(intake_guide, encoding="utf-8")

    acceptance_package = """# Research-Lead Acceptance Package

## Acceptance is pending

No human acceptance is entered by this package. The controlling acceptance form remains blank, and this document is not a substitute signature or approval.

Before deciding, the accountable research lead must review the source inventory and hashes, the frozen Reviewer 4 submission and verification evidence, the source-grounded PM03 decision, all 101 issue decisions and 34 execution decisions, the eligible-data and historical-preservation record, the research report and limitations register, and each provenance exception.

## Exact artifact binding

The builder records `acceptance_snapshot_sha256` in `PHASE_5_FINAL_COMPLETION_MANIFEST.json`. A final acceptance submission must quote that exact lowercase SHA-256 in `accepted_artifact_sha256`, select the existing lead vocabulary (`ACCEPT`, `ACCEPT_WITH_LIMITATIONS`, `REJECT`, `DEFER`), state scope and limitations, identify the accountable lead and qualification reference, provide an approval reference, and use an explicit UTC timestamp. Any change to a source file or relevant prior decision submission changes the snapshot; regenerate and review the new snapshot before acceptance.

## Required human record

Use the existing `docs/research_redesign/phase_5/closure/PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md` and the machine-readable intake record together. Record the exact reviewed hash, scope, limitations, decision, identity, qualification, rationale, date, and approval reference. Do not edit historical manifests to make hashes match.

Even a valid `ACCEPT` or `ACCEPT_WITH_LIMITATIONS` record does not cause this package to close Phase 5. The accountable owner must separately follow the existing closure governance and validate the resulting tracker update. Phase 5 remains `OPEN` until that authorized process is completed.
"""
    (PACKAGE / "RESEARCH_LEAD_ACCEPTANCE_PACKAGE.md").write_text(acceptance_package, encoding="utf-8")

    source_counts = {
        "protected_files": sum(row["protected"] == "true" for row in source_rows),
        "source_hash_matches_previous_audit": sum(row["hash_matches_previous_audit"] == "true" for row in source_rows),
        "source_hashes_differ_from_previous_audit": sum(row["hash_matches_previous_audit"] == "false" for row in source_rows),
    }
    pending_count = sum(row["current_status"] != "COMPLETE" for row in decision_rows)
    ready_report = f"""# Phase 5 Final Completion Readiness Report

**Computed status:** `{computed_status}`  
**Phase 5:** `OPEN`  
**Phase 6:** `PREPARATION_ONLY`  
**Phase 7:** `UNAUTHORIZED`  
**execution_authorized:** `false`

## Source-derived coverage

- Source inventory rows: {len(source_rows)}; protected rows: {source_counts['protected_files']}.
- Prior-audit source hashes equal current hashes: {source_counts['source_hash_matches_previous_audit']}; differ: {source_counts['source_hashes_differ_from_previous_audit']}. A prior-audit difference is a surfaced provenance fact, not permission to rewrite a source.
- Human decision units: {len(decision_rows)}; complete accepted units: {len(decision_rows) - pending_count}; pending/follow-up units: {pending_count}.
- Quarantine coverage: {q_issue_count} unique issue decisions and {q_execution_count} unique execution decisions.
- Reviewer 4 verification checks: {len(reviewer_checks)}. A separate submission acceptance and qualification/independence review remain required.
- Immutable human submission records currently present: {len(all_submissions)}.
- Open provenance exception records: {len(provenance_rows)}; none are silently resolved by this builder.

## Current determination

The source packages establish preparation artifacts and mechanical counts, not human decisions. PM03-C10 / PM-C6 remains pending unless a properly validated, immutable human submission is present. Quarantine rows remain quarantined and excluded; even `ELIGIBLE_AFTER_VERIFICATION` needs separate authorization and never triggers restoration here. Reviewer 4 structural validity is not qualification or independence. H1/H2/H3 are repeated judgments from one person, not three independent reviewers. AI streams are advisory, not ground truth or votes.

The prior closure audit's expected completion-audit hash (`e5ed00f1...`, 6,449 bytes) still differs from current HEAD/worktree (`531d8f51...`, 6,448 bytes), and the historical Reviewer 4 manifest pin differs from later/current manifest versions. The Reviewer 3 review-packet runner pin is traceable to its Git source; that does not bind the Batch 1 per-execution runtime. Exact details are retained in `PROVENANCE_EXCEPTION_REGISTER.csv` and the linked historical reconciliation source.

## Human actions still required

1. Resolve the 10 Reviewer 4 verification checks and separately accept or reject the 200-row submission.
2. Complete PM03 adjudication and separate research-lead acceptance.
3. Complete all 101 issue and 34 execution decisions and their separate lead acceptance; keep all records quarantined absent further authorization.
4. Review and explicitly resolve or accept each provenance limitation; accept the evidence/limitations record.
5. Record final research-lead acceptance against the generated snapshot hash, then follow the separate closure-tracker process.

## Explicit non-actions

This build performs no provider calls, live model calls, experiment runs, reruns, automatic adjudication, consensus inference, score corrections, quarantine restoration, historical-output edits, reviewer qualification verification, or Phase 5 closure. It does not update the existing closure tracker.
"""
    (PACKAGE / "PHASE_5_FINAL_COMPLETION_READINESS_REPORT.md").write_text(ready_report, encoding="utf-8")

    # The snapshot excludes the final acceptance record and dynamic summary/status files.
    stable_paths = [
        "docs/research_redesign/phase_5/final_completion/PHASE_5_REQUIREMENTS_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/PHASE_5_BLOCKER_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/SOURCE_EVIDENCE_AND_PROVENANCE_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/PROVENANCE_EXCEPTION_REGISTER.csv",
        "docs/research_redesign/phase_5/final_completion/PHASE_5_FINAL_COMPLETION_PLAYBOOK.md",
        "docs/research_redesign/phase_5/final_completion/HUMAN_DECISION_INTAKE_GUIDE.md",
        "docs/research_redesign/phase_5/final_completion/HUMAN_DECISION_INTAKE_TEMPLATE.csv",
        "docs/research_redesign/phase_5/final_completion/RESEARCH_LEAD_ACCEPTANCE_PACKAGE.md",
        "docs/research_redesign/phase_5/final_completion/build_phase5_final_completion.py",
        "docs/research_redesign/phase_5/final_completion/validate_phase5_final_completion.py",
        "tests/test_phase5_final_completion.py",
    ]
    snapshot = snapshot_payload(source_rows, decision_rows, stable_paths, all_submissions, root)
    snapshot_hash = sha256_bytes(canonical_json(snapshot))
    package_file_entries = []
    for relative in package_files:
        path = root / relative
        if path.is_file():
            package_file_entries.append({"path": relative, "sha256": sha256_file(path), "bytes": path.stat().st_size})
    protected_sources = [
        {"path": row["path"], "sha256": row["current_sha256"], "bytes": row["bytes"]}
        for row in source_rows
        if row["protected"] == "true"
    ]
    manifest = {
        "manifest_type": "PHASE_5_FINAL_COMPLETION_CONTROL_CENTER",
        "manifest_version": "1.0.0",
        "computed_status": computed_status,
        "phase5_status": "OPEN",
        "phase6_status": "PREPARATION_ONLY",
        "phase7_status": "UNAUTHORIZED",
        "execution_authorized": False,
        "human_decisions_created_by_builder": False,
        "automatic_adjudication": False,
        "automatic_quarantine_restoration": False,
        "historical_outputs_modified": False,
        "provider_calls_by_builder": 0,
        "experiment_runs_by_builder": 0,
        "branch": git_output(root, "branch", "--show-current") or "UNAVAILABLE",
        "head": git_output(root, "rev-parse", "HEAD") or "UNAVAILABLE",
        "counts": status["counts"],
        "acceptance_snapshot_sha256": snapshot_hash,
        "acceptance_snapshot_definition": "SHA-256 of canonical JSON binding current source hashes, prior human submission hashes except final acceptance, safety-state constants, and stable control-center artifacts.",
        "acceptance_snapshot_inputs": snapshot,
        "source_artifacts": source_rows,
        "protected_source_files": protected_sources,
        "package_files": package_file_entries,
        "source_integrity_errors": source_errors,
        "submission_bundle_errors": bundle_errors,
    }
    (PACKAGE / "PHASE_5_FINAL_COMPLETION_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return manifest


def submit_csv(source_path: Path) -> Path:
    if not source_path.is_file():
        raise ValidationError(f"Submission CSV does not exist: {source_path}")
    with source_path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or tuple(reader.fieldnames) != REQUIRED_TEMPLATE_COLUMNS:
            raise ValidationError("Submission CSV columns must exactly match HUMAN_DECISION_INTAKE_TEMPLATE.csv")
        rows = list(reader)
    if not rows:
        raise ValidationError("Submission CSV contains no decision rows")

    # Build the current mechanical register before checking a human submission.
    build(ROOT)
    register = load_decision_register(ROOT)
    _, existing_keys, errors = read_submission_bundles(PACKAGE)
    if errors:
        raise ValidationError("; ".join(errors))
    validated_rows = validate_submission_rows(rows, register, existing_keys)
    final_acceptance = [
        row
        for row in validated_rows
        if row["decision_id"] == "PHASE5-LEAD::FINAL"
        and row["stage"] == "RESEARCH_LEAD_ACCEPTANCE"
    ]
    if final_acceptance:
        manifest = load_json(PACKAGE / "PHASE_5_FINAL_COMPLETION_MANIFEST.json")
        status = load_json(PACKAGE / "PHASE_5_FINAL_COMPLETION_STATUS.json")
        validate_final_acceptance_binding(
            validated_rows,
            status["computed_status"],
            manifest["acceptance_snapshot_sha256"],
        )

    body = {
        "schema_version": 1,
        "submitted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "records": validated_rows,
    }
    digest = sha256_bytes(canonical_json(body))
    bundle = dict(body)
    bundle["sha256"] = digest
    folder = PACKAGE / "submissions"
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / f"sha256-{digest}.json"
    try:
        with destination.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(bundle, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
    except FileExistsError as exc:
        raise ValidationError("This exact submission bundle already exists; immutable storage refused overwrite") from exc
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submit", type=Path, help="validate and immutably store a human decision CSV")
    args = parser.parse_args()
    try:
        if args.submit:
            stored = submit_csv(args.submit.resolve())
            print(f"IMMUTABLE_SUBMISSION_STORED {stored.relative_to(ROOT)}")
        manifest = build(ROOT)
        print(
            "BUILT "
            f"status={manifest['computed_status']} "
            f"decision_units={manifest['counts']['required_decision_units']} "
            f"acceptance_snapshot_sha256={manifest['acceptance_snapshot_sha256']}"
        )
    except (OSError, ValueError, KeyError, ValidationError) as exc:
        print(f"BUILD_FAILED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
