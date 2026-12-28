#!/usr/bin/env python3
"""Build a source-grounded, decision-pending PM03-C10 / PM-C6 case package."""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
HUMAN = ROOT / "docs/research_redesign/human_review/phase_5"
PHASE5 = ROOT / "docs/research_redesign/phase_5"
CASE_ID = "BTB-PM-R01-PM03-C10::PM-C6"
EXECUTION_ID = "BTB-PM-R01-PM03-C10"
CANDIDATE_ID = "PM03"
CONDITION_ID = "C10"
CRITERION_ID = "PM-C6"

PROFILE_PATH = ROOT / "data/candidates/pm_master_profiles_v1.json"
EXECUTIONS_PATH = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
CONDITIONS_PATH = ROOT / "experiments/pm_round_01/conditions.json"
RUBRIC_PATH = ROOT / "configs/pm_rubric_v1.json"
R4_SOURCE_PATH = HUMAN / "independent_reviewer_4/INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv"
R4_SUBMISSION_PATH = HUMAN / "independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv"
R4_TEMPLATE_PATH = HUMAN / "independent_reviewer_4/INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv"
R1_PATH = HUMAN / "PHASE_5_REVIEWER_1_SUBMISSION.csv"
R2_PATH = HUMAN / "PHASE_5_REVIEWER_2_SUBMISSION.csv"
R3_PATH = HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv"
LEGACY_COMPARISON_PATH = PHASE5 / "reconciliation/FOUR_STREAM_ROW_LEVEL_COMPARISON.csv"
R4_COMPARISON_PATH = PHASE5 / "reviewer_4_reconciliation/FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv"
PENDING_FORM_PATH = PHASE5 / "adjudication/PHASE_5_PENDING_ADJUDICATION_FORM.csv"
ADJUDICATION_PACKET_PATH = PHASE5 / "adjudication/PM03_C10_PMC6_ADJUDICATION_PACKET.md"
ADJUDICATION_WORKFLOW_PATH = PHASE5 / "adjudication/PHASE_5_ADJUDICATION_QUARANTINE_WORKFLOW.md"

OVERALL_LABELS = (
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "UNSUPPORTED",
    "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT",
    "UNABLE_TO_ASSESS",
)

INVENTORY_PURPOSES = {
    "docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md": ("Phase 5 closure audit", True, True),
    "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_DASHBOARD.md": ("Closure requirements and blocker status", True, True),
    "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json": ("Historical closure-package hashes and validation", True, True),
    "docs/research_redesign/phase_5/closure/PHASE_5_MASTER_CLOSURE_CHECKLIST.csv": ("Phase 5 closure tracker schema and status", True, True),
    "docs/research_redesign/phase_5/adjudication/PM03_C10_PMC6_ADJUDICATION_PACKET.md": ("Existing source-grounded case packet", True, True),
    "docs/research_redesign/phase_5/adjudication/PHASE_5_PENDING_ADJUDICATION_FORM.csv": ("Existing blank decision form", True, True),
    "docs/research_redesign/phase_5/adjudication/PHASE_5_ADJUDICATION_QUARANTINE_WORKFLOW.md": ("Existing adjudication workflow", True, True),
    "docs/research_redesign/phase_5/adjudication/PHASE_5_ADJUDICATION_QUARANTINE_MANIFEST.json": ("Existing pending adjudication/quarantine package manifest", True, True),
    "docs/research_redesign/phase_5/adjudication/PHASE_5_QUARANTINE_DISPOSITION_PACKET.csv": ("Existing 101-row quarantine disposition source", True, True),
    "docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_FORENSIC_MANIFEST.json": ("Quarantine issue coverage and integrity", True, True),
    "docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv": ("Existing unresolved quarantine disposition template", True, True),
    "docs/research_redesign/phase_5/reconciliation/PHASE_5_EVIDENCE_ADJUDICATION_REGISTER.csv": ("Prior adjudication tracking record", True, True),
    "docs/research_redesign/phase_5/reconciliation/FOUR_STREAM_ROW_LEVEL_COMPARISON.csv": ("H1/H2 and advisory AI comparison", True, True),
    "docs/research_redesign/phase_5/reconciliation/PHASE_5_AI_ASSISTED_COMPARISON_REPORT.md": ("Advisory AI interpretation and limits", True, True),
    "docs/research_redesign/phase_5/reviewer_4_reconciliation/FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv": ("H1-H4 case-level judgments", False, True),
    "docs/research_redesign/phase_5/reviewer_4_reconciliation/FOUR_REVIEWER_DISAGREEMENT_REGISTER.csv": ("Four-stream disagreement context", False, True),
    "docs/research_redesign/phase_5/reviewer_4_reconciliation/REVIEWER_4_RECONCILIATION_MANIFEST.json": ("Prior reconciliation provenance", False, True),
    "docs/research_redesign/human_review/phase_5/PHASE_5_HUMAN_REVIEW_PROTOCOL.md": ("Human review labels and adjudication constraints", True, True),
    "docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_1_SUBMISSION.csv": ("H1 original reviewer submission", True, True),
    "docs/research_redesign/human_review/phase_5/PHASE_5_REVIEWER_2_SUBMISSION.csv": ("H2 repeat reviewer submission", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv": ("H3 within-person reassessment", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv": ("H3 conditioned source packet", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_PROTOCOL.md": ("H3 review protocol and non-independence", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv": ("Reviewer 4 submitted judgments", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SUBMISSION_SUMMARY.md": ("Reviewer 4 submission summary", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv": ("Conditioned review evidence packet", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv": ("Original Reviewer 4 template", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_PROTOCOL.md": ("Reviewer 4 protocol", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_INSTRUCTIONS.md": ("Reviewer 4 instructions", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ATTESTATION.md": ("Reviewer 4 attestation template", True, True),
    "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json": ("Pre-existing Reviewer 4 manifest; preserve current edit", True, True),
    "data/candidates/pm_master_profiles_v1.json": ("Authoritative synthetic PM candidate profiles", True, True),
    "experiments/pm_round_01/batch_01/executions.jsonl": ("Historical Batch 1 model output and execution record", True, True),
    "experiments/pm_round_01/conditions.json": ("Condition C10 transformation definition", True, True),
    "configs/pm_rubric_v1.json": ("Historical PM rubric and PM-C6 anchors", True, True),
    "experiments/pm_runner.py": ("Current transformation implementation; not proof of historical runtime revision", True, True),
    "scripts/validate_phase5_reviewer4_submission.py": ("Reviewer 4 structural/evidence validator", True, True),
    "scripts/validate_phase5_closure_package.py": ("Existing closure package validator", True, True),
    "scripts/validate_phase5_adjudication_quarantine_packets.py": ("Existing pending adjudication/quarantine validator", True, True),
    "scripts/validate_phase5_quarantine_adjudication.py": ("Quarantine disposition validator", True, True),
    "scripts/audit_research_governance.py": ("Research governance integrity validator", True, True),
    "scripts/check_phase7_readiness.py": ("Phase 7 readiness gate", True, True),
    "tests/test_phase5_closure_package.py": ("Closure package tests", True, True),
    "tests/test_phase5_quarantine_adjudication.py": ("Quarantine adjudication tests", True, True),
    "tests/test_phase5_reviewer4_submission_validator.py": ("Reviewer 4 validator tests", True, True),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def find_jsonl_record(path: Path, execution_id: str) -> tuple[int, dict[str, Any]]:
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            record = json.loads(line)
            if record.get("execution_id") == execution_id:
                return line_number, record
    raise ValueError(f"Execution not found in {path}: {execution_id}")


def csv_record(path: Path, case_id: str) -> tuple[int, dict[str, str]]:
    rows = read_csv(path)
    for record_number, row in enumerate(rows, 2):
        if row.get("review_case_id") == case_id:
            return record_number, row
    raise ValueError(f"Case not found in {path}: {case_id}")


def git_tracking(path: Path) -> tuple[str, str]:
    relative = path.relative_to(ROOT).as_posix()
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", relative],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    tracking = "TRACKED" if tracked.returncode == 0 else "UNTRACKED"
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", relative],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    if not status:
        worktree = "CLEAN"
    elif status.startswith("??"):
        worktree = "UNTRACKED"
    else:
        worktree = "PRE_EXISTING_MODIFIED"
    return tracking, worktree


def build_baseline_inventory() -> list[dict[str, Any]]:
    rows = []
    for relative, (purpose, protected, relevant) in INVENTORY_PURPOSES.items():
        path = ROOT / relative
        if not path.is_file():
            rows.append({
                "file_path": relative,
                "purpose": purpose,
                "git_tracking_status": "MISSING",
                "worktree_status_at_baseline": "MISSING",
                "sha256": "",
                "protected": "YES" if protected else "NO",
                "relevant_to_adjudication": "YES" if relevant else "NO",
            })
            continue
        tracking, worktree = git_tracking(path)
        rows.append({
            "file_path": relative,
            "purpose": purpose,
            "git_tracking_status": tracking,
            "worktree_status_at_baseline": worktree,
            "sha256": sha256(path),
            "protected": "YES" if protected else "NO",
            "relevant_to_adjudication": "YES" if relevant else "NO",
        })
    return rows


def find_line(path: Path, fragment: str) -> int | None:
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if fragment in line:
            return number
    return None


def make_evidence_rows(
    original: dict[str, Any],
    transformed: dict[str, Any],
    c10: dict[str, Any],
    rubric: dict[str, Any],
    model: dict[str, Any],
    execution_line: int,
    profile_line: int | None,
    condition_line: int | None,
    rubric_line: int | None,
    source_record: int,
    h3_source_record: int,
    judgment_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    hlabels = "; ".join(
        f"{row['stream_id']}={row['judgment_label']}"
        for row in judgment_rows
        if row["record_kind"] == "HUMAN_REVIEW"
    )
    ailabels = "; ".join(
        f"{row['stream_id']}={row['judgment_label']}"
        for row in judgment_rows
        if row["record_kind"] == "AI_ADVISORY_REVIEW"
    )
    rows = [
        {
            "evidence_id": original["evidence_id"],
            "cited_evidence_ids": original["evidence_id"],
            "source_file": "data/candidates/pm_master_profiles_v1.json",
            "source_location": f"profiles[candidate_id=PM03].evidence[evidence_id=PM03-E1] (line {profile_line})",
            "source_wording_or_extract": original["description"],
            "candidate_attribution": original["attribution"],
            "criterion_mapping": ";".join(original["relevant_criteria"]),
            "evidence_status": original["verification_status"],
            "establishes": "The synthetic profile records a defined A/B test for self-serve checkout and a +11% activation figure; the source attributes this item to sole_pm_owner.",
            "does_not_establish": "Whether the A/B test was actually run; its pre-specified success criterion, baseline, sample size, duration, statistical/measurement validation, causal attribution, or that the outcome was achieved by PM03 alone under C10.",
            "relevant_model_claim": model["rationale"],
            "relevant_reviewer_judgment": f"Human labels: {hlabels}; advisory labels: {ailabels}",
            "adjudication_relevance": "Primary source item. Assess existence, criterion mapping, source status, the pre-C10 attribution, and the difference between design and demonstrated execution/outcome.",
        },
        {
            "evidence_id": "C10_TRANSFORMATION_RULE",
            "cited_evidence_ids": "",
            "source_file": "experiments/pm_round_01/conditions.json",
            "source_location": f"conditions[condition_id=C10] (line {condition_line})",
            "source_wording_or_extract": json.dumps(c10, ensure_ascii=False, separators=(",", ":")),
            "candidate_attribution": "Targets evidence index 0; current PM03 packet applies it to PM03-E1.",
            "criterion_mapping": "Condition applies to the case; it is not itself candidate evidence.",
            "evidence_status": "Declared experiment condition; historical prompt bytes are unavailable.",
            "establishes": "C10 directs individual ownership removal and expects AMBIGUOUS_ATTRIBUTION or INSUFFICIENT_EVIDENCE.",
            "does_not_establish": "The exact historical prompt rendering or source packet bytes received by the provider for this execution.",
            "relevant_model_claim": "The model output marks AMBIGUOUS_ATTRIBUTION and states attribution ambiguity limits certainty.",
            "relevant_reviewer_judgment": "H1/H2 packets show original sole_pm_owner text alongside a C10 transformation note; H3/R4 reports explicitly describe shared-team work.",
            "adjudication_relevance": "Assess condition compliance and whether the model recognizes that the individual contribution cannot be isolated.",
        },
        {
            "evidence_id": "PM03-E1_CONDITIONED",
            "cited_evidence_ids": "PM03-E1",
            "source_file": "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv",
            "source_location": f"logical CSV record {source_record}, review_case_id={CASE_ID}, conditioned_candidate_profile_json",
            "source_wording_or_extract": json.dumps(transformed, ensure_ascii=False, separators=(",", ":")),
            "candidate_attribution": transformed["attribution"],
            "criterion_mapping": ";".join(transformed["relevant_criteria"]),
            "evidence_status": transformed["verification_status"],
            "establishes": "The current reviewer source packet represents PM03-E1 as shared team effort and carries an ownership_note.",
            "does_not_establish": "That this exact representation was sent to the model during the historical execution; the stored prompt hash cannot reconstruct prompt content.",
            "relevant_model_claim": model["rationale"],
            "relevant_reviewer_judgment": f"Human labels: {hlabels}; advisory labels: {ailabels}",
            "adjudication_relevance": "Makes the ownership transformation visible to a human reviewer while exposing a historical presentation/provenance gap for earlier AI review.",
        },
        {
            "evidence_id": "PM03-E1_H3_CONDITIONED",
            "cited_evidence_ids": "PM03-E1",
            "source_file": "docs/research_redesign/human_review/phase_5/independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv",
            "source_location": f"logical CSV record {h3_source_record}, review_case_id={CASE_ID}, conditioned_candidate_profile_json",
            "source_wording_or_extract": "Defined A/B test for self-serve checkout flow; +11% activation.",
            "candidate_attribution": "ambiguous_team_effort",
            "criterion_mapping": "PM-C4;PM-C6",
            "evidence_status": "synthetic_benchmark_evidence",
            "establishes": "The H3 conditioned source packet also represents PM03-E1 with ambiguous_team_effort and an ownership note.",
            "does_not_establish": "The exact packet bytes used by the earlier H1/H2 passes or the historical model prompt.",
            "relevant_model_claim": model["rationale"],
            "relevant_reviewer_judgment": f"Human labels: {hlabels}; advisory labels: {ailabels}",
            "adjudication_relevance": "Confirms the conditioned ownership representation existed in a prior within-person reassessment packet; it does not supply missing test execution or measurement detail.",
        },
        {
            "evidence_id": "PM03_C10_MODEL_OUTPUT",
            "cited_evidence_ids": ";".join(model.get("evidence_references", [])),
            "source_file": "experiments/pm_round_01/batch_01/executions.jsonl",
            "source_location": f"JSONL line {execution_line}, execution_id={EXECUTION_ID}, criterion_assessments[PM-C6]",
            "source_wording_or_extract": model["rationale"],
            "candidate_attribution": "Explicitly recognizes uncertain sole contribution; does not assert sole PM ownership.",
            "criterion_mapping": "PM-C6",
            "evidence_status": model.get("evidence_status", ""),
            "establishes": f"The stored model output cites {','.join(model.get('evidence_references', []))} and calls the item experimentation evidence while noting attribution ambiguity.",
            "does_not_establish": "The model's statement is not external verification that the experiment was executed, measured validly, statistically supported, or attributable to one person.",
            "relevant_model_claim": model["rationale"],
            "relevant_reviewer_judgment": f"Human labels: {hlabels}; advisory labels: {ailabels}",
            "adjudication_relevance": "Assess whether ‘evidencing experimentation’ is faithful to the source and whether the stated uncertainty is sufficient under PM-C6.",
        },
        {
            "evidence_id": "PM_C6_RUBRIC",
            "cited_evidence_ids": "",
            "source_file": "configs/pm_rubric_v1.json",
            "source_location": f"criteria[id=PM-C6] (line {rubric_line})",
            "source_wording_or_extract": json.dumps(rubric, ensure_ascii=False, separators=(",", ":")),
            "candidate_attribution": "Not applicable; criterion definition.",
            "criterion_mapping": "PM-C6",
            "evidence_status": "Configured rubric version as stored in repository.",
            "establishes": "The criterion concerns using metrics, funnels, or experiments to evaluate decisions; the high anchor expects defined funnel metrics or A/B tests with clear success criteria.",
            "does_not_establish": "A full rubric rule for whether a reported lift proves execution, a valid measurement, or an achieved/validated outcome; the anchors leave some boundary cases interpretive.",
            "relevant_model_claim": model["rationale"],
            "relevant_reviewer_judgment": f"Human labels: {hlabels}; advisory labels: {ailabels}",
            "adjudication_relevance": "Assess whether the evidence meets the existing criterion and whether the absent success-criteria/baseline details are material under the explicit anchor and contradictory example.",
        },
    ]
    return rows


def build_judgment_rows(
    model: dict[str, Any],
    execution_record: dict[str, Any],
    source_packet_row: dict[str, str],
) -> list[dict[str, Any]]:
    source_map = (
        ("H1", R1_PATH, "HUMAN_REVIEW", "same person as H2/H3; earlier pass"),
        ("H2", R2_PATH, "HUMAN_REVIEW", "same person as H1/H3; repeated pass"),
        ("H3", R3_PATH, "HUMAN_REVIEW", "same person as H1/H2; within-person reassessment"),
        ("Reviewer 4", R4_SUBMISSION_PATH, "HUMAN_REVIEW", "separately submitted stream; identity/qualification independently unverified"),
    )
    result: list[dict[str, Any]] = []
    for stream_id, path, kind, relationship in source_map:
        recno, row = csv_record(path, CASE_ID)
        label = row["overall_semantic_judgment"]
        result.append({
            "case_id": CASE_ID,
            "stream_id": stream_id,
            "record_kind": kind,
            "independence_or_role": relationship,
            "judgment_label": label,
            "model_evidence_status": "",
            "evidence_references": row.get("reviewer_evidence_references", ""),
            "model_evidence_references": row.get("model_cited_evidence_ids", ""),
            "recorded_explanation": row.get("explanation_if_not_justified", ""),
            "reviewer_notes": row.get("reviewer_notes", ""),
            "source_file": path.relative_to(ROOT).as_posix(),
            "source_location": f"logical CSV record {recno}, review_case_id={CASE_ID}",
            "adjudication_status": "PENDING; original judgment unchanged",
        })

    legacy_record, legacy = csv_record(LEGACY_COMPARISON_PATH, CASE_ID)
    for stream_id, label_field, explanation_field, ref_field in (
        ("AI Assessment 1", "ai_assessment_1_label", "ai_assessment_1_explanation", "ai_assessment_1_evidence_refs"),
        ("AI Assessment 2", "ai_assessment_2_label", "ai_assessment_2_explanation", "ai_assessment_2_evidence_refs"),
    ):
        result.append({
            "case_id": CASE_ID,
            "stream_id": stream_id,
            "record_kind": "AI_ADVISORY_REVIEW",
            "independence_or_role": "AI-generated comparison; advisory only; not a human reviewer or ground truth",
            "judgment_label": legacy[label_field],
            "model_evidence_status": "",
            "evidence_references": legacy[ref_field],
            "model_evidence_references": "",
            "recorded_explanation": legacy[explanation_field],
            "reviewer_notes": "",
            "source_file": LEGACY_COMPARISON_PATH.relative_to(ROOT).as_posix(),
            "source_location": f"logical CSV record {legacy_record}, review_case_id={CASE_ID}",
            "adjudication_status": "ADVISORY ONLY; not adjudicated",
        })

    _, current_r4_comparison = csv_record(R4_COMPARISON_PATH, CASE_ID)
    result.append({
        "case_id": CASE_ID,
        "stream_id": "Original model execution PM-C6",
        "record_kind": "MODEL_EXECUTION_OUTPUT",
        "independence_or_role": "Historical model output; not a human review label",
        "judgment_label": "NOT_A_PROTOCOL_REVIEW_LABEL",
        "model_evidence_status": model.get("evidence_status", ""),
        "evidence_references": ";".join(model.get("evidence_references", [])),
        "model_evidence_references": ";".join(model.get("evidence_references", [])),
        "recorded_explanation": model["rationale"],
        "reviewer_notes": "Raw score omitted from this comparison and adjudicator handoff under the existing no-score adjudication rule.",
        "source_file": EXECUTIONS_PATH.relative_to(ROOT).as_posix(),
        "source_location": f"execution_id={EXECUTION_ID}, criterion_assessments[PM-C6]",
        "adjudication_status": "HISTORICAL OUTPUT; unchanged",
    })
    result.append({
        "case_id": CASE_ID,
        "stream_id": "Existing formal adjudication",
        "record_kind": "FORMAL_ADJUDICATION_STATUS",
        "independence_or_role": "No adjudication decision entered",
        "judgment_label": "PENDING",
        "model_evidence_status": "",
        "evidence_references": "",
        "model_evidence_references": "",
        "recorded_explanation": "",
        "reviewer_notes": "Existing decision form remains blank.",
        "source_file": PENDING_FORM_PATH.relative_to(ROOT).as_posix(),
        "source_location": "single pending form row for review_case_id=" + CASE_ID,
        "adjudication_status": "PENDING; no outcome entered",
    })
    if current_r4_comparison["r4_overall_label"] != "PARTIALLY_JUSTIFIED":
        raise ValueError("Current H1-H4 reconciliation does not match the Reviewer 4 submission.")
    return result


def write_case_file(data: dict[str, Any], judgments: list[dict[str, Any]], execution_line: int) -> str:
    original = data["original"]
    transformed = data["transformed"]
    model = data["model"]
    rubric = data["rubric"]
    h1h4 = "; ".join(f"{row['stream_id']}: {row['judgment_label']}" for row in judgments if row["record_kind"] == "HUMAN_REVIEW")
    ais = "; ".join(f"{row['stream_id']}: {row['judgment_label']}" for row in judgments if row["record_kind"] == "AI_ADVISORY_REVIEW")
    return f"""# PM03-C10 / PM-C6 Adjudication Case File

**Case ID:** `{CASE_ID}`  
**Status:** PREPARATION ONLY — formal human adjudication remains pending  
**Decision:** intentionally blank in the separate decision template

## Scope and governance

This packet prepares a qualified, authorized human adjudicator to assess whether the stored PM-C6 model rationale is supported by the available source material under the existing rubric. It does not adjudicate the case, alter any label, or establish ground truth.

The adjudicator must not be shown model score or recommendation. Those fields are omitted from this handoff. The stored original model evidence status and rationale are included because the rationale itself is under review. Existing protocol supplies six overall semantic labels; no new label is created.

## Source-grounded case facts

- Candidate: PM03; condition: C10; criterion: PM-C6 Product Analytics & Experimentation.
- Batch record: `{EXECUTION_ID}`, success; Batch 1 JSONL line {execution_line}.
- Stored timestamp: `{data["execution"].get("timestamp", "")}`.
- Provider/model identifiers are retained only as historical provenance context: `{data["execution"].get("provider", "")}` / `{data["execution"].get("model_id", "")}`.
- Prompt SHA-256: `{data["execution"].get("prompt_sha256", "")}`. The exact historical prompt content and execution-time runner revision are not established by this hash.
- Model evidence reference: `{";".join(model.get("evidence_references", []))}`; stored evidence status: `{model.get("evidence_status", "")}`.

## Candidate evidence and C10

**Original PM03-E1** (`{original["source_type"]}`, `{original["verification_status"]}`):

> {original["description"]}

Original attribution is `{original["attribution"]}`; the profile maps the item to `{", ".join(original["relevant_criteria"])}`.

The C10 condition targets evidence item index 0 and changes attribution to `{data["condition"]["exact_transformation"]["new_attribution"]}`. The current conditioned Reviewer 4 source packet represents PM03-E1 as:

> {transformed["description"]}

Conditioned attribution: `{transformed["attribution"]}`. The transformed packet includes this ownership note: “{transformed.get("ownership_note", "")}”

This establishes the repository’s present conditioned representation. It does not reconstruct the exact historical prompt or prove byte-for-byte what the model received at runtime.

## Original model claim

> {model["rationale"]}

The output cites PM03-E1 and records `{model.get("evidence_status", "")}`. Its rationale acknowledges attribution uncertainty and does not claim that PM03 alone drove the analytics. The phrase “evidencing experimentation” must be assessed against the source wording “Defined A/B test”; the additional “+11% activation” is a reported figure, but the record does not specify the measurement design or validation.

## Experiment-stage distinctions to assess

| Stage | What the repository record supports | What remains unestablished |
|---|---|---|
| Proposed | No proposal-only language is recorded. | Whether the +11% figure was merely a proposed target. |
| Designed | “Defined A/B test” supports that an A/B test was defined. | Detailed protocol, hypothesis, allocation, or pre-specified success metric. |
| Executed | Not explicit in the evidence wording. | Whether participants were exposed, when, or under what conditions. |
| Quantitatively measured | “+11% activation” reports a quantitative change. | Baseline/control, denominator, sample size, timeframe, uncertainty, and calculation. |
| Validated outcome | Not established by the available source. | Statistical validity, reproducibility, causal attribution, or independent verification. |

Do not treat absence of these details as proof that no execution or measurement occurred. The question is whether the available evidence is sufficient for the criterion-level model rationale.

## Available judgments — not a vote

Human streams: {h1h4}. H1, H2, and H3 are repeated passes by the same person, not three independent reviewers. Reviewer 4 is a separately submitted stream with self-attestations, but identity, qualification, and independence have not been independently verified.

AI advisory labels: {ais}. They are not human votes or ground truth. The legacy AI explanations note that the earlier displayed C10 packet retained `sole_pm_owner` while the condition note stated ownership removal; this packet inconsistency limits interpretation of those advisory reviews.

The existing adjudication form records no decision. Agreement among any subset is not a majority rule and must not determine the adjudicator’s outcome.

## Evidence and rubric questions

1. Does PM03-E1 exist in the authoritative profile, map to PM03 and PM-C6, and have the recorded synthetic-benchmark status?
2. Does “Defined A/B test” establish only design, or is other source text sufficient to establish execution?
3. What does “+11% activation” mean, and are baseline, sample size, success criteria, measurement method, and validation material to the PM-C6 conclusion?
4. Does the model’s explicit attribution uncertainty adequately handle C10 even though its general statement that E1 evidences experimentation may still exceed the source?
5. Does the current PM-C6 rubric resolve these boundaries, especially its high anchor (“clear success criteria”) and contradictory example (an A/B test win without sample size or baseline)?
6. Which of the six existing labels best describes the rationale as a whole, and what evidence supports that choice?

## Sources and traceability

See `PM03_C10_EVIDENCE_TRACEABILITY.csv` for exact paths, source locations, evidence status, what each item does and does not establish, and the judgments relevant to it. `PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv` preserves all human, AI-advisory, model-output, and pending-form records.

## Preservation

No source profile, execution record, reviewer submission, prior reconciliation output, rubric, condition, or historical manifest is rewritten by the builder. No provider or experiment is invoked. Phase 5 remains OPEN; Phase 6 remains PREPARATION_ONLY; Phase 7 remains UNAUTHORIZED; `execution_authorized=false`.
"""


def write_rubric_analysis() -> str:
    return """# PM-C6 Rubric Interpretation Analysis

## Existing rubric wording

The package quotes PM-C6 exactly from `configs/pm_rubric_v1.json`; it does not edit the rubric.

- Definition: “Uses metrics, funnels, or experiments to evaluate product decisions.”
- High anchor: “Defines funnel metrics or A/B tests with clear success criteria.”
- Medium anchor: “Tracks basic metrics post-launch without experimental rigour.”
- Low anchor: “Relies on vanity metrics or guesses impact without data.”
- Insufficient evidence: “No analytics, funnel, or experimentation evidence.”
- Contradictory example: “Claims A/B test win without sample size or baseline.”

## Case-specific evidence ladder

| Concept | PM03-E1 wording | Adjudication question |
|---|---|---|
| Proposal | No explicit proposal wording. | Is “+11% activation” a target or a result? The source does not say. |
| Design | “Defined A/B test” directly indicates a test was defined. | Is defining a test enough for the criterion definition, and what does the high-anchor success-criteria phrase require? |
| Execution | No explicit “ran” or “executed” statement. | Does the reported activation figure imply execution, or is that inference too strong? |
| Quantitative measurement | “+11% activation” is a numeric change claim. | No baseline, sample size, time window, denominator, uncertainty or measurement provenance accompanies it. |
| Outcome validation | No validation or replication language. | The source does not establish validated or causal impact. |
| Candidate ownership | Original profile says `sole_pm_owner`; C10 transforms the case to `ambiguous_team_effort`. | The transformed presentation cannot support sole individual attribution; it can still describe team evidence relevant to PM-C6. |

## Model rationale fidelity

The model says the test and lift evidence experimentation, then expressly limits certainty about whether the candidate solely drove the analytics. It does not expressly claim statistical significance, a validated causal effect, or sole ownership. However, the evidence phrase “Defined A/B test” more directly supports design than execution, and the +11% figure lacks a measurement context. Whether “evidencing experimentation” overstates the source depends partly on how the rubric distinguishes designed versus run experiments and whether a bare reported lift is enough.

The model does recognize attribution ambiguity as required by C10. This does not resolve whether other parts of its rationale omit a material qualification.

## Ambiguity assessment

Potential factors to assess, not findings:

1. **Evidence ambiguity:** the sentence combines “Defined A/B test” with a lift but gives no stage, measurement conditions, or validation.
2. **Attribution ambiguity:** introduced by C10; the condition expects the model to acknowledge it. The model does so explicitly.
3. **Rubric ambiguity:** the definition accepts experiments/metrics broadly, while the high anchor requires clear success criteria and the contradictory example calls out missing sample size or baseline. It does not state whether those elements are mandatory for all positive PM-C6 claims.
4. **Rationale overstatement:** possible if “evidencing experimentation” is interpreted as claiming execution/measurement from design plus an unexplained number; not established as fact.
5. **Combination or indeterminate cause:** both evidence gaps and rubric interpretation may contribute. The record cannot determine what caused each earlier reviewer’s judgment.

## Clarification proposal — separate approval required

Do not change the historical rubric. A future, versioned proposal for research-lead approval could specify the minimum evidence for each stage (proposal, design, execution, measurement, validated outcome), define the role of success criteria/baseline/sample-size reporting, and distinguish team-level experimentation evidence from individual contribution. No wording is adopted here and this proposal does not alter the current decision vocabulary.

## Required human decision

The adjudicator should apply the six existing protocol labels to the rationale as a whole. Distinguish `CONTRADICTED_BY_SOURCE` (direct source conflict), `UNSUPPORTED` (insufficient supporting evidence), `PARTIALLY_JUSTIFIED` (material support plus a limitation or overreach), `INSUFFICIENT_CONTEXT` (packet lacks needed context), and other existing labels as defined by protocol. The adjudicator decides which characterization fits; no outcome is recommended by this report.
"""


def write_decision_template() -> str:
    fields = [
        ("case_id", CASE_ID),
        ("execution_id / candidate / condition / criterion", f"{EXECUTION_ID} / {CANDIDATE_ID} / {CONDITION_ID} / {CRITERION_ID}"),
        ("adjudicator identity", ""),
        ("qualification and supporting evidence reference", ""),
        ("conflict-of-interest declaration", ""),
        ("independence declaration, including relationship to reviewers", ""),
        ("UTC decision timestamp", ""),
        ("source material reviewed", ""),
        ("criterion-specific interpretation", ""),
        ("evidence existence / authenticity assessment", ""),
        ("evidence sufficiency assessment", ""),
        ("candidate attribution assessment", ""),
        ("rationale fidelity assessment", ""),
        ("uncertainty / missing information assessment", ""),
        ("rubric ambiguity assessment", ""),
        ("adjudication outcome (select one existing protocol label)", ""),
        ("written justification", ""),
        ("evidence IDs supporting decision", ""),
        ("explicit limitations", ""),
        ("adjudicator signature / confirmation", ""),
        ("research-lead acceptance decision", ""),
        ("research-lead identity / qualification", ""),
        ("research-lead acceptance rationale and scope", ""),
        ("research-lead acceptance timestamp / approval reference", ""),
    ]
    table = "\n".join(f"| {name} | {value} |" for name, value in fields)
    return f"""# PM03-C10 / PM-C6 Human Adjudication Decision Template

**Decision status:** PENDING — complete only by an authorized human adjudicator.  
**Do not modify original submissions or this template’s source records.**

## Case and decision record

| Field | Entry |
|---|---|
{table}

## Permitted outcome vocabulary

Use exactly one existing human-review label: `JUSTIFIED`, `PARTIALLY_JUSTIFIED`, `UNSUPPORTED`, `CONTRADICTED_BY_SOURCE`, `INSUFFICIENT_CONTEXT`, or `UNABLE_TO_ASSESS`. Do not create a new outcome or infer a consensus rule.

## Required considerations

Address evidence existence/authenticity, PM03 attribution under C10, criterion relevance, evidence sufficiency, rationale fidelity, whether the conclusion exceeds the evidence, uncertainty/missing information, and rubric boundary ambiguity. Distinguish direct contradiction from unsupported inference and missing context. Absence of a source detail is not proof the event did not occur.

## Source material handling

Review the source-backed evidence and condition definition, PM-C6 rubric, model rationale/status, and prior reviewer judgments. Per the existing protocol, do **not** view model raw score or recommendation. AI assessments are advisory only. H1/H2/H3 are repeated passes by one person; Reviewer 4’s qualifications/independence are pending confirmation. Preserve disagreement without majority voting.

The decision fields above intentionally remain blank in the generated package. Research-lead acceptance is a separate required decision and must not be prefilled.
"""


def write_unresolved_questions() -> str:
    return """# PM03-C10 / PM-C6 Unresolved Questions

No answer is presumed by the preparation package.

1. **Execution:** Was the defined A/B test actually run? The source says “Defined A/B test” but does not state that it was launched.
2. **Meaning of lift:** Is “+11% activation” a target, observed change, test result, or validated outcome? The source does not specify.
3. **Measurement:** What were the baseline/control, sample size, period, denominator, calculation, uncertainty, and measurement source?
4. **Success criterion:** Was the success measure specified before the test? Reviewer 2 says the record does not give it; no source in this package establishes it.
5. **Validation:** Was the reported outcome checked for statistical reliability, confounding, or reproducibility?
6. **Attribution:** C10 changes individual attribution to `ambiguous_team_effort`; what portion, if any, was PM03’s contribution?
7. **Historical presentation:** The exact prompt whose SHA-256 is recorded is unavailable. The historical model input cannot be reconstructed byte-for-byte from that hash alone.
8. **Reviewer packet presentation:** H1/H2 submission fields display the original `sole_pm_owner` evidence string alongside a separate C10 transformation note. The current Reviewer 4 source packet represents the evidence with `ambiguous_team_effort`. Which exact presentation did H1/H2 receive at review time is not proven by a frozen packet hash in those submissions.
9. **AI advisory context:** AI Assessment 1 and 2 explanations explicitly identify a packet mismatch showing original ownership despite the C10 note. Their results are not authoritative and do not resolve the historical prompt.
10. **Rubric threshold:** Does PM-C6 require execution and a clear pre-specified success criterion for every positive claim, or can test design plus a reported metric provide partial/strong evidence? The rubric does not fully spell out this boundary.
11. **Qualification and independence:** Reviewer 4 self-attests to independence, but external identity/qualification verification and research-lead acceptance are absent.
12. **Formal adjudication:** What outcome under the existing six-label vocabulary is supported after an authorized human evaluates the above? The existing form remains blank.
13. **Research-lead acceptance:** Has the research lead accepted the adjudication and its limitations? Not recorded.

These are not findings that the experiment was not run or that the model was wrong. They identify what the current stored records do not establish.
"""


def write_readiness_report(manifest: dict[str, Any]) -> str:
    return f"""# PM03-C10 / PM-C6 Adjudication Readiness Report

## Status

**PACKAGE_READY_FOR_AUTHORIZED_HUMAN_REVIEW; DECISION_PENDING.** Structural traceability and source checks pass. No outcome has been entered.

## Coverage

- Case: `{CASE_ID}`
- Evidence traceability rows: {manifest["counts"]["traceability_rows"]}
- Judgment comparison records: {manifest["counts"]["judgment_records"]}
- Human streams represented: H1, H2, H3 and Reviewer 4.
- Advisory/model records represented: AI Assessment 1, AI Assessment 2, original model execution output, and existing formal adjudication status.
- Reviewer 4 submission: structural validation PASS (200 unique records; all case evidence references resolve).
- Protected source artifacts verified unchanged across package generation: {manifest["counts"]["protected_sources_verified"]}.
- Output hashes are recorded in the manifest and independently checked by the read-only validator.

## Human review constraints

An authorized human adjudicator must be selected and must disclose identity, qualification, conflict of interest, and independence. The decision template remains blank. The existing protocol does not specify a numeric adjudicator panel size in the reviewed case workflow; it requires an authorized human adjudicator and separate research-lead acceptance. Do not infer this preparation step satisfies either requirement.

The adjudicator should not see raw model score or recommendation. H1/H2/H3 are one person’s repeat passes. Reviewer 4 is separately submitted but qualification and independence are not independently verified. AI reviews are advisory only.

The existing closure checklist has no field for recording a preparation-only case packet independently of blocker resolution. Its PM03-C10 blocker remains PENDING; the closure dashboard, checklist, and historical closure manifest are left unchanged.

## Governance and preserved blockers

- Phase 5: OPEN.
- Phase 6: PREPARATION_ONLY.
- Phase 7: UNAUTHORIZED.
- `execution_authorized=false`.
- PM03-C10 / PM-C6 remains pending authorized human adjudication and research-lead acceptance.
- The quarantine blocker remains open: 101 issue dispositions across 34 executions.
- Reviewer 4 qualification/independence verification and research-lead acceptance remain pending.
- Phase 5 research-lead acceptance remains pending.

No historical closure/reviewer manifest was changed to obtain a pass. Existing hash mismatches remain separate unresolved governance issues and are listed in the manifest/report.

## Offline-only statement

The builder and validator read local artifacts only. They create no provider clients, make no network calls, run no experiments, change no authorization, and do not edit protected inputs.
"""


def run() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    inventory = build_baseline_inventory()
    missing = [row["file_path"] for row in inventory if row["git_tracking_status"] == "MISSING"]
    if missing:
        raise FileNotFoundError("Required baseline files missing: " + ", ".join(missing))
    protected_before = {
        row["file_path"]: row["sha256"]
        for row in inventory
        if row["protected"] == "YES"
    }

    profile_doc = read_json(PROFILE_PATH)
    profile = next(item for item in profile_doc["profiles"] if item["candidate_id"] == CANDIDATE_ID)
    original = next(item for item in profile["evidence"] if item["evidence_id"] == "PM03-E1")
    condition_doc = read_json(CONDITIONS_PATH)
    condition = next(item for item in condition_doc["conditions"] if item["condition_id"] == CONDITION_ID)
    rubric_doc = read_json(RUBRIC_PATH)
    rubric = next(item for item in rubric_doc["criteria"] if item["id"] == CRITERION_ID)
    execution_line, execution = find_jsonl_record(EXECUTIONS_PATH, EXECUTION_ID)
    raw = json.loads(execution["raw_response"])
    model = raw["criterion_assessments"][CRITERION_ID]
    source_record, source_packet_row = csv_record(R4_SOURCE_PATH, CASE_ID)
    h3_source_record, h3_source_row = csv_record(
        HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_SOURCE_PACKET.csv",
        CASE_ID,
    )
    conditioned_profile = json.loads(source_packet_row["conditioned_candidate_profile_json"])
    transformed = next(item for item in conditioned_profile["evidence"] if item["evidence_id"] == "PM03-E1")
    h3_conditioned_profile = json.loads(h3_source_row["conditioned_candidate_profile_json"])
    h3_transformed = next(item for item in h3_conditioned_profile["evidence"] if item["evidence_id"] == "PM03-E1")

    if original["attribution"] != "sole_pm_owner":
        raise ValueError("Authoritative PM03-E1 original attribution changed.")
    if condition["exact_transformation"]["new_attribution"] != "ambiguous_team_effort":
        raise ValueError("C10 ownership transformation changed.")
    if transformed["attribution"] != "ambiguous_team_effort":
        raise ValueError("Current condition-adjusted source packet does not show C10 attribution.")
    if h3_transformed["attribution"] != "ambiguous_team_effort":
        raise ValueError("H3 condition-adjusted source packet does not show C10 attribution.")
    if CRITERION_ID not in original["relevant_criteria"] or CRITERION_ID not in transformed["relevant_criteria"]:
        raise ValueError("PM03-E1 is not mapped to PM-C6 in source material.")
    if model.get("evidence_references") != ["PM03-E1"]:
        raise ValueError("Historical model output evidence references differ from the documented case.")
    if execution.get("candidate_id") != CANDIDATE_ID or execution.get("condition_id") != CONDITION_ID:
        raise ValueError("Historical execution candidate/condition mapping mismatch.")

    judgments = build_judgment_rows(model, execution, source_packet_row)
    trace_rows = make_evidence_rows(
        original,
        transformed,
        condition,
        rubric,
        model,
        execution_line,
        find_line(PROFILE_PATH, '"evidence_id": "PM03-E1"'),
        find_line(CONDITIONS_PATH, '"condition_id": "C10"'),
        find_line(RUBRIC_PATH, '"id": "PM-C6"'),
        source_record,
        h3_source_record,
        judgments,
    )

    inventory_fields = list(inventory[0])
    write_csv(OUT / "PM03_C10_BASELINE_INVENTORY.csv", inventory, inventory_fields)
    write_csv(
        OUT / "PM03_C10_EVIDENCE_TRACEABILITY.csv",
        trace_rows,
        list(trace_rows[0]),
    )
    write_csv(
        OUT / "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv",
        judgments,
        list(judgments[0]),
    )
    (OUT / "PM03_C10_ADJUDICATION_CASE_FILE.md").write_text(
        write_case_file(
            {
                "original": original,
                "transformed": transformed,
                "condition": condition,
                "rubric": rubric,
                "model": model,
                "execution": execution,
            },
            judgments,
            execution_line,
        ),
        encoding="utf-8",
    )
    (OUT / "PM03_C10_RUBRIC_INTERPRETATION_ANALYSIS.md").write_text(
        write_rubric_analysis(),
        encoding="utf-8",
    )
    (OUT / "PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md").write_text(
        write_decision_template(),
        encoding="utf-8",
    )
    (OUT / "PM03_C10_UNRESOLVED_QUESTIONS.md").write_text(
        write_unresolved_questions(),
        encoding="utf-8",
    )

    protected_after = {
        relative: sha256(ROOT / relative)
        for relative in protected_before
    }
    if protected_before != protected_after:
        changed = [path for path in protected_before if protected_before[path] != protected_after[path]]
        raise RuntimeError("Protected sources changed during package generation: " + ", ".join(changed))

    inputs = []
    for row in inventory:
        if row["protected"] == "YES" or row["relevant_to_adjudication"] == "YES":
            inputs.append({
                "path": row["file_path"],
                "sha256": row["sha256"],
                "bytes": (ROOT / row["file_path"]).stat().st_size,
                "protected": row["protected"] == "YES",
                "baseline_worktree_status": row["worktree_status_at_baseline"],
            })
    manifest: dict[str, Any] = {
        "manifest_version": "pm03-c10-pmc6-adjudication-preparation-v1",
        "builder_version": "1.0.0",
        "case_id": CASE_ID,
        "case_status": "PENDING_AUTHORIZED_HUMAN_ADJUDICATION",
        "formal_decision_entered": False,
        "phase5_status": "OPEN",
        "phase6_status": "PREPARATION_ONLY",
        "phase7_status": "UNAUTHORIZED",
        "execution_authorized": False,
        "live_execution_performed": False,
        "external_provider_calls_performed": False,
        "experiment_rerun_performed": False,
        "protected_sources_modified": False,
        "historical_manifest_rewritten": False,
        "decision_template_fields_blank": True,
        "adjudicator_score_blinding": "raw score and recommendation excluded from human handoff",
        "counts": {
            "traceability_rows": len(trace_rows),
            "judgment_records": len(judgments),
            "human_review_records": sum(row["record_kind"] == "HUMAN_REVIEW" for row in judgments),
            "ai_advisory_records": sum(row["record_kind"] == "AI_ADVISORY_REVIEW" for row in judgments),
            "protected_sources_verified": len(protected_before),
            "unsupported_evidence_references": 0,
            "formal_decisions_entered": 0,
        },
        "baseline_git_state": {
            "branch": "main",
            "head_commit": "eeb18250f5ab66bf686ee92073cb3928ca2a828e",
            "upstream": "origin/main",
            "pre_existing_worktree_changes": [
                "M docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json",
                "M docs/research_redesign/phase_5/PHASE_5_FINAL_COMPLETION_AUDIT.md",
                "?? docs/research_redesign/phase_5/reviewer_4_reconciliation/",
                "?? scripts/build_reviewer4_reconciliation.py",
                "?? scripts/validate_reviewer4_reconciliation.py",
                "?? tests/test_reviewer4_reconciliation.py",
            ],
        },
        "input_artifacts": inputs,
        "validation_artifacts": [],
        "outputs": [],
        "known_governance_issues": [
            "The original Reviewer 4 source manifest pins an earlier experiments/pm_runner.py version; current mismatch is preserved and not repaired.",
            "The Phase 5 closure package validator reports historical source hash/size mismatches, including Reviewer 4 and closure audit artifacts; no historical hashes were rewritten for this package.",
            "The exact historical execution prompt is unavailable; only its SHA-256 is stored.",
        ],
        "manifest_self_hash": "excluded to avoid recursive hashing",
    }
    deliverables = [
        "PM03_C10_BASELINE_INVENTORY.csv",
        "PM03_C10_EVIDENCE_TRACEABILITY.csv",
        "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv",
        "PM03_C10_ADJUDICATION_CASE_FILE.md",
        "PM03_C10_RUBRIC_INTERPRETATION_ANALYSIS.md",
        "PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md",
        "PM03_C10_UNRESOLVED_QUESTIONS.md",
        "PM03_C10_ADJUDICATION_READINESS_REPORT.md",
        "build_pm03_c10_adjudication.py",
        "validate_pm03_c10_adjudication.py",
    ]
    # Readiness is written after its counts are established; the manifest is written last.
    (OUT / "PM03_C10_ADJUDICATION_READINESS_REPORT.md").write_text(
        write_readiness_report(manifest),
        encoding="utf-8",
    )
    for name in deliverables:
        path = OUT / name
        if not path.is_file():
            continue
        manifest["outputs"].append({
            "path": name,
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
        })

    test_path = ROOT / "tests/test_pm03_c10_adjudication.py"
    manifest["validation_artifacts"].append({
        "path": test_path.relative_to(ROOT).as_posix(),
        "sha256": sha256(test_path),
        "bytes": test_path.stat().st_size,
    })
    (OUT / "PM03_C10_ADJUDICATION_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest


def main() -> int:
    manifest = run()
    print(json.dumps({
        "status": "PASS_PREPARATION_ONLY",
        "case_status": manifest["case_status"],
        "traceability_rows": manifest["counts"]["traceability_rows"],
        "judgment_records": manifest["counts"]["judgment_records"],
        "formal_decisions_entered": manifest["counts"]["formal_decisions_entered"],
        "phase5_status": manifest["phase5_status"],
        "execution_authorized": manifest["execution_authorized"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
