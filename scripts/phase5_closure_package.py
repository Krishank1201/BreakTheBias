#!/usr/bin/env python3
"""Build the consolidated Phase 5 closure decision package without adjudicating."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/research_redesign/phase_5"
OUT = BASE / "closure"
QUARANTINE = BASE / "quarantine_forensic_investigation"
ADJUDICATION = BASE / "adjudication"
REVIEWER4 = ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_4"
GOVERNANCE = ROOT / "docs/research_redesign/governance"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(output_dir: Path = OUT) -> dict[str, object]:
    quarantine_issue = read_csv(QUARANTINE / "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv")
    quarantine_impact = read_csv(QUARANTINE / "QUARANTINE_IMPACT_ASSESSMENT.csv")
    quarantine_recover = read_csv(QUARANTINE / "QUARANTINE_EXECUTION_RECOVERABILITY.csv")
    quarantine_class = read_csv(QUARANTINE / "QUARANTINE_ISSUE_CLASSIFICATION.csv")
    packet = read_csv(ADJUDICATION / "PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv")

    if len(quarantine_issue) != 101:
        raise ValueError("Expected 101 issue disposition rows")
    if len({row["quarantine_issue_id"] for row in quarantine_issue}) != 101:
        raise ValueError("Duplicate issue ID in consolidated disposition input")
    if len(quarantine_recover) != 34:
        raise ValueError("Expected 34 quarantine execution rows")

    impact_by_issue = {row["issue_id"]: row for row in quarantine_impact}
    class_by_issue = {row["issue_id"]: row for row in quarantine_class}
    recover_by_execution = {row["execution_id"]: row for row in quarantine_recover}
    source_by_issue = {row["quarantine_issue_id"]: row for row in packet}

    issues_by_execution: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in quarantine_issue:
        issues_by_execution[row["execution_id"]].append(row)

    priority_rank = {"HIGH": 1, "MODERATE": 2, "UNKNOWN": 3, "LOW": 4}
    consolidated_rows: list[dict[str, object]] = []
    for execution_id in sorted(issues_by_execution):
        rows = issues_by_execution[execution_id]
        issue_ids = [row["quarantine_issue_id"] for row in rows]
        impacts = [impact_by_issue[item]["impact_category"] for item in issue_ids]
        priority = min((priority_rank[item] for item in impacts), default=4)
        priority_name = next(name for name, rank in priority_rank.items() if rank == priority)
        failure_types = ";".join(sorted(set(class_by_issue[item]["primary_classification"] for item in issue_ids)))
        trace_refs = ";".join(sorted(set(row["referenced_evidence_id"] for row in rows)))
        recover = recover_by_execution[execution_id]
        first = rows[0]
        consolidated_rows.append({
            "execution_id": execution_id,
            "candidate_id": first["candidate_id"],
            "condition_id": first["condition_id"],
            "issue_count": len(rows),
            "issue_ids": ";".join(issue_ids),
            "reference_failure_type": failure_types,
            "impact_category": priority_name,
            "impact_distribution": recover["impact_distribution"],
            "recoverability_assessment": recover["recoverability_outcome"],
            "evidence_traceability": trace_refs,
            "recommended_review_priority": priority,
            "issue_level_decision_fields": "BLANK",
            "shared_execution_final_disposition": "",
            "final_decision_explanation": "",
            "decision_maker": "",
            "decision_date": "",
            "approval_reference": "",
            "recovery_conditions": "",
        })

    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(
        output_dir / "PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv",
        consolidated_rows,
        [
            "execution_id",
            "candidate_id",
            "condition_id",
            "issue_count",
            "issue_ids",
            "reference_failure_type",
            "impact_category",
            "impact_distribution",
            "recoverability_assessment",
            "evidence_traceability",
            "recommended_review_priority",
            "issue_level_decision_fields",
            "shared_execution_final_disposition",
            "final_decision_explanation",
            "decision_maker",
            "decision_date",
            "approval_reference",
            "recovery_conditions",
        ],
    )

    dashboard = """# Phase 5 Closure Dashboard

**Current status:** PHASE 5 OPEN. This dashboard is decision-ready but is not a closure decision.

| Requirement | Current state | Required action | Responsible role | Completion evidence |
|---|---|---|---|---|
| Independent review | Pending | Onboard a genuinely independent reviewer and obtain 200 judgments | Research lead / Reviewer 4 | Frozen valid submission and attestations |
| PM03-C10/PM-C6 adjudication | Pending | Complete formal adjudication | Authorized adjudicator | Signed blank decision form |
| Quarantine issues | Pending | Complete 101 issue dispositions across 34 executions | Research lead / authorized adjudicator | Validated 101/34 disposition register |
| Research acceptance | Pending | Review evidence, limitations and unresolved work | Accountable research lead | Explicit ACCEPT / ACCEPT_WITH_LIMITATIONS / REJECT / DEFER |

## Technical status

Technically validated:

- Batch 1 integrity and 200 eligible criterion-level records;
- 101 quarantine issues across 34 executions with zero overlap against eligible 200;
- Independent Reviewer 4 package and hashes;
- Quarantine forensic classification and traceability;
- Existing Phase 5 and governance validators.

Human decision pending:

- Genuine independent review;
- PM03-C10/PM-C6 adjudication;
- 101 quarantine disposition entries;
- Research-lead acceptance.

Completed:

- Structural preparation and forensic investigation.

Blocked:

- Phase 5 closure;
- Phase 6 ground truth;
- Phase 7 execution authorization.

## Supporting artifacts

- [Final completion audit](../PHASE_5_FINAL_COMPLETION_AUDIT.md)
- [Independent Reviewer 4 manifest](../../../human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json)
- [PM03-C10/PM-C6 adjudication packet](../adjudication/PM03_C10_PMC6_ADJUDICATION_PACKET.md)
- [Quarantine forensic investigation](../quarantine_forensic_investigation/PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION_REPORT.md)
- [Consolidated quarantine workbook](PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv)
- [Master approval register](../../governance/MASTER_APPROVAL_REGISTER.csv)
"""
    (output_dir / "PHASE_5_CLOSURE_DASHBOARD.md").write_text(dashboard, encoding="utf-8")

    minimum = """# Phase 5 Minimum Closure Requirements

## Mandatory scientific requirements

1. A genuinely independent human review of the 200 eligible criterion-level records, with reviewer qualifications, conflict screening, prior-participation and exposure attestations, and a frozen valid submission.
2. An accountable human adjudication of PM03-C10/PM-C6, preserving both previous judgments and documenting the evidence and decision.
3. 101 issue-level quarantine dispositions and 34 execution-level disposition records, with any recovery separately approved and validated.
4. Eligible-dataset integrity, final evidence/limitations acceptance and historical evidence preservation.
5. Explicit research-lead acceptance of the exact accepted Phase 5 artifacts.

## Methodological deviations

A methodological deviation may replace independent review only if the research lead formally approves:

- the reason independent review cannot be obtained;
- which scientific conclusion the deviation preserves;
- the exact alternative evidence or safeguards;
- the added limitations and risk;
- named accountable authority and approval evidence.

An approved deviation does not grant closure by itself. It must address the loss of independent-review evidence explicitly.

## Optional improvements

Additional reviewer experience, more repeated runs and expanded candidate data may strengthen future work but are not substitutes for the four mandatory decision records above.

## Not research closure requirements

Passing engineering validators, rubric clarification experiment readiness, Phase 7 configuration validation and passing unit tests do not themselves authorize or close research.
"""
    (output_dir / "PHASE_5_MINIMUM_CLOSURE_REQUIREMENTS.md").write_text(minimum, encoding="utf-8")

    h3_row = next(
        row for row in read_csv(
            ROOT / "docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv"
        )
        if row["review_case_id"] == "BTB-PM-R01-PM03-C10::PM-C6"
    )
    four_stream = read_csv(BASE / "reconciliation/FOUR_STREAM_ROW_LEVEL_COMPARISON.csv")
    ai_row = next(
        row for row in four_stream
        if row["review_case_id"] == "BTB-PM-R01-PM03-C10::PM-C6"
    )
    brief = f"""# PM03-C10/PM-C6 Final Decision Brief

**Case:** `BTB-PM-R01-PM03-C10::PM-C6`  
**Status:** Pending authorized human adjudication.

## Original evidence

PM03-E1: “Defined A/B test for self-serve checkout flow; +11% activation.”  
Original attribution: `sole_pm_owner`. C10 transforms the first evidence item to `ambiguous_team_effort`.

Criterion PM-C6 requires analytics or experimentation evidence and a clear success criterion under the existing rubric.

## Preserved human judgments

- H1 / H2 nomenclature: H1 was completed earlier by one person and H2 was a repeat by the same person.
- H1: `JUSTIFIED`
- H2: `PARTIALLY_JUSTIFIED`
- H3 within-person reassessment: `{h3_row["overall_semantic_judgment"]}`
- H1 note: The evidence supports an A/B test and activation lift; the model acknowledges shared ownership and uncertainty.
- H2 explanation: The evidence reports an A/B test and result but no pre-set success measure.
- H3 explanation: {h3_row["explanation_if_not_justified"]}

These are same-person observations, not independent inter-reviewer disagreement.

## AI advisory observations

AI Stream 1: `{ai_row["ai_assessment_1_label"]}` — advisory only.  
AI Stream 2: `{ai_row["ai_assessment_2_label"]}` — advisory only.  
Neither AI stream is a human vote or ground truth.

## Precise disagreement

Attribution ambiguity and absence of a pre-set success measure are separate concerns. The adjudicator must decide whether the model rationale is justified as a whole and which source/criterion interpretation applies.

## Decision required

Enter one source-grounded adjudication outcome, rationale, evidence references, adjudicator identity/attestation and date in the existing blank adjudication form.

Available outcomes remain to be selected by the authorized adjudicator. Do not infer an outcome from the record or majority pattern.
"""
    (output_dir / "PM03_C10_PMC6_FINAL_DECISION_BRIEF.md").write_text(brief, encoding="utf-8")

    acceptance = """# Phase 5 Research-Lead Acceptance Form

**Status:** Blank approval form. No acceptance decision is recorded.

## Required confirmations

- [ ] Eligible dataset integrity is confirmed.
- [ ] The three-pass H1/H2/H3 limitation is acknowledged; they are same-person repeat judgments, not independent reliability.
- [ ] Independent review status is confirmed: completed or formally waived only with approved methodological deviation evidence.
- [ ] PM03-C10/PM-C6 adjudication is complete and preserved.
- [ ] All 101 quarantine issues and 34 executions have explicit disposition decisions or a separately approved waiver.
- [ ] Unresolved limitations and synthetic-data restrictions are acknowledged.
- [ ] Original human submissions and historical findings are preserved.
- [ ] The Phase 5 findings and conclusions are accepted within the documented limitations.

## Decision

- ACCEPT
- ACCEPT_WITH_LIMITATIONS
- REJECT
- DEFER

## Approval fields

- Research-lead name or approved identifier:
- Decision:
- Decision date:
- Evidence/limitations reference:
- Independent-review evidence reference:
- PM03-C10/PM-C6 adjudication reference:
- Quarantine disposition register reference:
- Signature or accountable approval reference:
- Notes:
"""
    (output_dir / "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md").write_text(acceptance, encoding="utf-8")

    checklist_fields = [
        "check_id",
        "description",
        "priority",
        "responsible_role",
        "required_action",
        "dependency",
        "evidence_required",
        "status",
        "approval_field",
        "completion_date",
    ]
    checklist_rows = [
        {
            "check_id": "P5-CL-001",
            "description": "Complete genuinely independent 200-record human review",
            "priority": "CRITICAL",
            "responsible_role": "Research lead / Independent Reviewer 4",
            "required_action": "Onboard reviewer; collect attestations; freeze and validate 200-row submission",
            "dependency": "Reviewer4 package",
            "evidence_required": "Frozen submission; independence/conflict attestation; validator result",
            "status": "PENDING",
            "approval_field": "",
            "completion_date": "",
        },
        {
            "check_id": "P5-CL-002",
            "description": "Adjudicate PM03-C10/PM-C6",
            "priority": "CRITICAL",
            "responsible_role": "Authorized adjudicator",
            "required_action": "Complete the blank source-grounded adjudication form",
            "dependency": "P5-CL-001 recommended but not forced",
            "evidence_required": "Signed adjudication; rationale; evidence; date; attestation",
            "status": "PENDING",
            "approval_field": "",
            "completion_date": "",
        },
        {
            "check_id": "P5-CL-003",
            "description": "Dispose of 101 quarantine issue rows across 34 executions",
            "priority": "CRITICAL",
            "responsible_role": "Research lead / authorized adjudicator",
            "required_action": "Complete issue and execution disposition fields",
            "dependency": "Quarantine forensic package",
            "evidence_required": "Validated disposition register; approval references; recovery conditions",
            "status": "PENDING",
            "approval_field": "",
            "completion_date": "",
        },
        {
            "check_id": "P5-CL-004",
            "description": "Obtain accountable research-lead Phase 5 acceptance",
            "priority": "CRITICAL",
            "responsible_role": "Accountable research lead",
            "required_action": "Review evidence/limitations and sign acceptance form",
            "dependency": "P5-CL-001; P5-CL-002; P5-CL-003",
            "evidence_required": "Acceptance decision, date, scope and approval reference",
            "status": "PENDING",
            "approval_field": "",
            "completion_date": "",
        },
    ]
    write_csv(
        output_dir / "PHASE_5_MASTER_CLOSURE_CHECKLIST.csv",
        checklist_rows,
        checklist_fields,
    )

    deliverable_names = [
        "PHASE_5_CLOSURE_DASHBOARD.md",
        "PHASE_5_MINIMUM_CLOSURE_REQUIREMENTS.md",
        "PM03_C10_PMC6_FINAL_DECISION_BRIEF.md",
        "PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv",
        "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md",
        "PHASE_5_MASTER_CLOSURE_CHECKLIST.csv",
    ]
    manifest = {
        "manifest_type": "PHASE_5_CLOSURE_PACKAGE",
        "status": "PREPARATION_ONLY",
        "phase5_status": "OPEN",
        "execution_authorized": False,
        "counts": {
            "issue_ids": len({row["quarantine_issue_id"] for row in quarantine_issue}),
            "execution_ids": len(issues_by_execution),
            "closure_blockers": 4,
        },
        "deliverables": [
            {
                "path": name,
                "size_bytes": (output_dir / name).stat().st_size,
                "sha256": sha256(output_dir / name),
            }
            for name in deliverable_names
        ],
        "source_artifacts": [
            {"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": sha256(path)}
            for path in [
                BASE / "PHASE_5_FINAL_COMPLETION_AUDIT.md",
                ADJUDICATION / "PHASE_5_PENDING_ADJUDICATION_FORM.csv",
                ADJUDICATION / "PM03_C10_PMC6_ADJUDICATION_PACKET.md",
                QUARANTINE / "QUARANTINE_FORENSIC_MANIFEST.json",
                QUARANTINE / "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv",
                REVIEWER4 / "INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json",
                GOVERNANCE / "MASTER_APPROVAL_REGISTER.csv",
            ]
        ],
        "human_decisions_completed": 0,
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    (output_dir / "PHASE_5_CLOSURE_PACKAGE_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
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
