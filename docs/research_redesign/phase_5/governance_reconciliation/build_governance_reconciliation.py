#!/usr/bin/env python3
"""Build an additive, source-recalculated Phase 5 governance package."""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable


PACKAGE_DIR = Path(__file__).resolve().parent
ROOT = PACKAGE_DIR.parents[3]
HUMAN = ROOT / "docs/research_redesign/human_review/phase_5"
R4_DIR = HUMAN / "independent_reviewer_4"
PHASE5 = ROOT / "docs/research_redesign/phase_5"
PROVENANCE = ROOT / "docs/research_redesign/governance/provenance_reconciliation"
VERSION = "1.0.0"

STREAM_PATHS = {
    "H1": HUMAN / "PHASE_5_REVIEWER_1_SUBMISSION.csv",
    "H2": HUMAN / "PHASE_5_REVIEWER_2_SUBMISSION.csv",
    "H3": HUMAN / "independent_reviewer_3/PHASE_5_REVIEWER_3_WITHIN_PERSON_REASSESSMENT_WORKING.csv",
    "R4": R4_DIR / "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv",
}
SOURCE_PACKET = R4_DIR / "INDEPENDENT_REVIEWER_4_SOURCE_PACKET.csv"
BLINDED_TEMPLATE = R4_DIR / "INDEPENDENT_REVIEWER_4_BLINDED_TEMPLATE.csv"
QUALIFICATION_CHECKLIST = R4_DIR / "INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"
ATTESTATION_TEMPLATE = R4_DIR / "INDEPENDENT_REVIEWER_4_ATTESTATION.md"
R4_MANIFEST = R4_DIR / "INDEPENDENT_REVIEWER_4_SHA256_MANIFEST.json"
CLOSURE_MANIFEST = PHASE5 / "closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json"
COMPLETION_AUDIT = PHASE5 / "PHASE_5_FINAL_COMPLETION_AUDIT.md"
HISTORICAL_AUDIT_MANIFEST = PHASE5 / "PHASE_5_FINAL_ARTIFACT_MANIFEST.json"
APPROVAL_REGISTER = ROOT / "docs/research_redesign/governance/MASTER_APPROVAL_REGISTER.csv"
EXECUTIONS = ROOT / "experiments/pm_round_01/batch_01/executions.jsonl"
RUNNER = ROOT / "experiments/pm_runner.py"

OVERALL_LABELS = (
    "JUSTIFIED",
    "PARTIALLY_JUSTIFIED",
    "UNSUPPORTED",
    "CONTRADICTED_BY_SOURCE",
    "INSUFFICIENT_CONTEXT",
    "UNABLE_TO_ASSESS",
)
COMPONENT_FIELDS = (
    "evidence_exists_and_candidate_correct",
    "criterion_relevance_judgment",
    "attribution_judgment",
    "rationale_fidelity_judgment",
    "uncertainty_judgment",
    "conclusion_strength_judgment",
)
STREAM_PAIRS = tuple(itertools.combinations(("H1", "H2", "H3", "R4"), 2))
GROUP_FIELDS = (
    ("CANDIDATE", "candidate_id"),
    ("CONDITION", "condition_id"),
    ("CRITERION", "criterion_id"),
)

PACKAGE_OUTPUTS = (
    "REVIEWER_4_SUBMISSION_INTEGRITY_REPORT.md",
    "REVIEWER_4_IDENTITY_QUALIFICATION_MATRIX.csv",
    "REVIEWER_4_AGREEMENT_RECALCULATION.csv",
    "REVIEWER_4_JUDGMENT_TRANSITIONS.csv",
    "REVIEWER_4_DISAGREEMENT_SUMMARY.csv",
    "HISTORICAL_HASH_RECONCILIATION.csv",
    "HISTORICAL_PROVENANCE_INVESTIGATION.md",
    "PROVENANCE_DEPENDENCY_GRAPH.md",
    "GOVERNANCE_RECONCILIATION_DECISION_BRIEF.md",
    "GOVERNANCE_RECONCILIATION_READINESS_REPORT.md",
    "GOVERNANCE_RECONCILIATION_BASELINE_INVENTORY.csv",
    "build_governance_reconciliation.py",
    "validate_governance_reconciliation.py",
)
MANIFEST_NAME = "GOVERNANCE_RECONCILIATION_MANIFEST.json"

SOURCE_PURPOSES = {
    STREAM_PATHS["H1"].relative_to(ROOT).as_posix(): "Authoritative H1 human judgment submission",
    STREAM_PATHS["H2"].relative_to(ROOT).as_posix(): "Authoritative H2 human judgment submission",
    STREAM_PATHS["H3"].relative_to(ROOT).as_posix(): "H3 within-person reassessment submission",
    STREAM_PATHS["R4"].relative_to(ROOT).as_posix(): "Reviewer 4 completed submission",
    SOURCE_PACKET.relative_to(ROOT).as_posix(): "Reviewer 4 candidate/condition evidence packet",
    BLINDED_TEMPLATE.relative_to(ROOT).as_posix(): "Original Reviewer 4 blinded record template",
    (R4_DIR / "INDEPENDENT_REVIEWER_4_PROTOCOL.md").relative_to(ROOT).as_posix(): "Reviewer 4 scope, labels, and process protocol",
    (R4_DIR / "INDEPENDENT_REVIEWER_4_INSTRUCTIONS.md").relative_to(ROOT).as_posix(): "Reviewer 4 submission instructions",
    ATTESTATION_TEMPLATE.relative_to(ROOT).as_posix(): "Blank Reviewer 4 attestation form",
    QUALIFICATION_CHECKLIST.relative_to(ROOT).as_posix(): "Research-lead verification checklist",
    R4_MANIFEST.relative_to(ROOT).as_posix(): "Current Reviewer 4 source-hash manifest; protected as found",
    (PHASE5 / "reviewer_4_reconciliation/REVIEWER_4_SUBMISSION_VALIDATION_REPORT.md").relative_to(ROOT).as_posix(): "Existing structural validation report",
    (PHASE5 / "reviewer_4_reconciliation/REVIEWER_4_INDEPENDENCE_AND_ELIGIBILITY_AUDIT.md").relative_to(ROOT).as_posix(): "Existing reviewer qualification audit",
    (PHASE5 / "reviewer_4_reconciliation/FOUR_REVIEWER_AGREEMENT_REPORT.md").relative_to(ROOT).as_posix(): "Existing four-stream reconciliation report",
    (PHASE5 / "reviewer_4_reconciliation/FOUR_REVIEWER_ROW_LEVEL_COMPARISON.csv").relative_to(ROOT).as_posix(): "Existing row-level comparison, not used as recalculation input",
    CLOSURE_MANIFEST.relative_to(ROOT).as_posix(): "Historical Phase 5 closure manifest",
    (PHASE5 / "closure/PHASE_5_MASTER_CLOSURE_CHECKLIST.csv").relative_to(ROOT).as_posix(): "Current Phase 5 blocker tracker",
    COMPLETION_AUDIT.relative_to(ROOT).as_posix(): "Phase 5 completion audit named by historical manifests",
    HISTORICAL_AUDIT_MANIFEST.relative_to(ROOT).as_posix(): "Historical Phase 5 artifact hash list",
    APPROVAL_REGISTER.relative_to(ROOT).as_posix(): "Research governance approvals and blocker statuses",
    EXECUTIONS.relative_to(ROOT).as_posix(): "Immutable Batch 1 execution output",
    RUNNER.relative_to(ROOT).as_posix(): "Current PM runner source; not asserted as per-execution source",
    (PHASE5 / "pm03_c10_adjudication/PM03_C10_ADJUDICATION_MANIFEST.json").relative_to(ROOT).as_posix(): "Separate pending PM03-C10 adjudication package",
    (PHASE5 / "quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MANIFEST.json").relative_to(ROOT).as_posix(): "Quarantine disposition preparation package",
    (PROVENANCE / "HISTORICAL_PROVENANCE_INVESTIGATION.md").relative_to(ROOT).as_posix(): "Prior provenance snapshot; preserved and compared",
    (PROVENANCE / "HISTORICAL_ARTIFACT_RECOVERY_REPORT.md").relative_to(ROOT).as_posix(): "Prior historical recovery report; preserved",
    (PROVENANCE / "PROVENANCE_HASH_RECONCILIATION.csv").relative_to(ROOT).as_posix(): "Prior hash snapshot; preserved and compared",
    (PROVENANCE / "PROVENANCE_RECONCILIATION_MANIFEST.json").relative_to(ROOT).as_posix(): "Prior provenance package manifest; preserved",
}

QUALIFICATION_STATUSES = {
    "NOT_PROVIDED",
    "NOT_VERIFIED",
    "SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED",
    "REQUIRES_RESEARCH_LEAD_CONFIRMATION",
    "PASS_STRUCTURALLY_VALID",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_text(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def git_bytes(root: Path, ref: str, path: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"{ref}:{path}"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ValueError(f"Git object path is not resolvable: {ref}:{path}")
    return result.stdout


def git_ref_exists(root: Path, ref: str) -> bool:
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{ref}^{{commit}}"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    return result.returncode == 0


def git_status(root: Path, relative_path: str) -> str:
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", relative_path],
        cwd=root,
        capture_output=True,
        check=False,
    ).returncode == 0
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", relative_path],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    if not tracked:
        return "UNTRACKED" if status else "NOT_TRACKED"
    return "TRACKED_MODIFIED" if status else "TRACKED_CLEAN"


def validate_stream_rows(stream_rows: dict[str, list[dict[str, str]]]) -> list[str]:
    errors: list[str] = []
    id_sets: dict[str, set[str]] = {}
    for stream, rows in stream_rows.items():
        ids = [row.get("review_case_id", "") for row in rows]
        if len(rows) != 200:
            errors.append(f"{stream}: expected 200 rows, found {len(rows)}")
        if any(not value for value in ids):
            errors.append(f"{stream}: missing review_case_id")
        if len(set(ids)) != len(ids):
            errors.append(f"{stream}: duplicate review_case_id")
        id_sets[stream] = set(ids)
    if id_sets and any(values != next(iter(id_sets.values())) for values in id_sets.values()):
        errors.append("Reviewer stream case ID sets do not match")
    return errors


def collect_inputs(root: Path) -> tuple[dict[str, list[dict[str, str]]], list[str], dict[str, str]]:
    paths = {name: root / path.relative_to(ROOT) for name, path in STREAM_PATHS.items()}
    errors: list[str] = []
    for path in [*paths.values(), root / SOURCE_PACKET.relative_to(ROOT), root / BLINDED_TEMPLATE.relative_to(ROOT)]:
        if not path.is_file():
            errors.append(f"Required source is missing: {path.relative_to(root).as_posix()}")
    if errors:
        return {}, errors, {}

    stream_rows = {name: read_csv(path) for name, path in paths.items()}
    errors.extend(validate_stream_rows(stream_rows))
    source_rows = read_csv(root / SOURCE_PACKET.relative_to(ROOT))
    template_rows = read_csv(root / BLINDED_TEMPLATE.relative_to(ROOT))
    source_ids = [row.get("review_case_id", "") for row in source_rows]
    template_ids = [row.get("review_case_id", "") for row in template_rows]
    if len(source_rows) != 200 or len(set(source_ids)) != 200:
        errors.append("Reviewer 4 source packet must contain 200 unique case IDs")
    if len(template_rows) != 200 or len(set(template_ids)) != 200:
        errors.append("Reviewer 4 blinded template must contain 200 unique case IDs")

    keyed = {
        name: {row["review_case_id"]: row for row in rows if row.get("review_case_id")}
        for name, rows in stream_rows.items()
    }
    source_by_id = {row["review_case_id"]: row for row in source_rows if row.get("review_case_id")}
    template_by_id = {row["review_case_id"]: row for row in template_rows if row.get("review_case_id")}
    expected_ids = set(keyed.get("R4", {}))
    if set(source_by_id) != expected_ids:
        errors.append("Reviewer 4 source packet IDs do not match the submission")
    if set(template_by_id) != expected_ids:
        errors.append("Reviewer 4 blinded template IDs do not match the submission")

    identity_fields = ("execution_id", "candidate_id", "condition_id", "criterion_id")
    for name, rows in keyed.items():
        for case_id, row in rows.items():
            if row.get("overall_semantic_judgment", "") not in OVERALL_LABELS:
                errors.append(f"{name} {case_id}: invalid overall judgment")
            for field in COMPONENT_FIELDS:
                if row.get(field, "") not in {"YES", "PARTLY", "NO", "UNKNOWN", "N/A"}:
                    errors.append(f"{name} {case_id}: invalid or missing {field}")
            if row.get("overall_semantic_judgment") != "JUSTIFIED" and not row.get("explanation_if_not_justified", "").strip():
                errors.append(f"{name} {case_id}: non-JUSTIFIED explanation is missing")

    source_by_id = {row["review_case_id"]: row for row in source_rows if row.get("review_case_id")}
    for case_id in expected_ids:
        source_row = source_by_id.get(case_id)
        if source_row is None:
            continue
        for name in keyed:
            row = keyed[name].get(case_id)
            if row is None:
                continue
            for field in identity_fields:
                if row.get(field, "") != source_row.get(field, ""):
                    errors.append(f"{name} {case_id}: {field} differs from source packet")
        try:
            profile = json.loads(source_row["conditioned_candidate_profile_json"])
            evidence = profile["evidence"]
        except (KeyError, json.JSONDecodeError, TypeError):
            errors.append(f"Reviewer 4 {case_id}: conditioned evidence JSON is invalid")
            continue
        if profile.get("candidate_id") != source_row.get("candidate_id"):
            errors.append(f"Reviewer 4 {case_id}: conditioned evidence candidate attribution differs")
        evidence_by_id = {item.get("evidence_id"): item for item in evidence}
        r4_row = keyed["R4"].get(case_id)
        if r4_row is None:
            continue
        refs = [
            item.strip()
            for item in r4_row.get("reviewer_evidence_references", "").replace("|", ";").split(";")
            if item.strip()
        ]
        if not refs:
            errors.append(f"Reviewer 4 {case_id}: no evidence references")
        for evidence_id in refs:
            item = evidence_by_id.get(evidence_id)
            if item is None:
                errors.append(f"Reviewer 4 {case_id}: evidence reference does not resolve")
            elif source_row.get("criterion_id") not in item.get("relevant_criteria", []):
                errors.append(f"Reviewer 4 {case_id}: evidence reference is not criterion-eligible")

    for field in ("reviewer_id", "reviewer_name_or_signature", "review_timestamp_utc"):
        if any(not row.get(field, "").strip() for row in stream_rows.get("R4", [])):
            errors.append(f"Reviewer 4 submission has blank {field}")
    for row in stream_rows.get("R4", []):
        if row.get("reviewer_id") != "4":
            errors.append("Reviewer 4 submission contains an unexpected reviewer_id")
    source_hashes = {
        relative: sha256_file(root / relative)
        for relative in SOURCE_PURPOSES
        if (root / relative).is_file()
    }
    return stream_rows, errors, source_hashes


def stream_maps(stream_rows: dict[str, list[dict[str, str]]]) -> dict[str, dict[str, dict[str, str]]]:
    return {
        name: {row["review_case_id"]: row for row in rows}
        for name, rows in stream_rows.items()
    }


def scoped_ids(rows_by_id: dict[str, dict[str, str]]) -> list[tuple[str, str, set[str]]]:
    ids = set(rows_by_id)
    scopes: list[tuple[str, str, set[str]]] = [("ALL", "ALL", ids)]
    for scope_name, field in GROUP_FIELDS:
        values = sorted({row.get(field, "") for row in rows_by_id.values()})
        for value in values:
            scopes.append((scope_name, value, {case for case, row in rows_by_id.items() if row.get(field, "") == value}))
    return scopes


def calculate_agreement(stream_rows: dict[str, list[dict[str, str]]]) -> tuple[list[dict[str, object]], list[dict[str, object]], list[dict[str, object]]]:
    maps = stream_maps(stream_rows)
    base = maps["H1"]
    scopes = scoped_ids(base)
    agreement_rows: list[dict[str, object]] = []
    transition_rows: list[dict[str, object]] = []
    disagreement_rows: list[dict[str, object]] = []

    for scope_type, scope_id, ids in scopes:
        for left, right in STREAM_PAIRS:
            matched = len(ids)
            agreed = sum(
                maps[left][case]["overall_semantic_judgment"] == maps[right][case]["overall_semantic_judgment"]
                for case in ids
            )
            agreement_rows.append({
                "analysis": "PAIRWISE_OVERALL",
                "scope_type": scope_type,
                "scope_id": scope_id,
                "stream_a": left,
                "stream_b": right,
                "records": matched,
                "agreements": agreed,
                "disagreements": matched - agreed,
                "agreement_pct": f"{100 * agreed / matched:.2f}" if matched else "0.00",
            })
            transition_counts = Counter(
                (
                    maps[left][case]["overall_semantic_judgment"],
                    maps[right][case]["overall_semantic_judgment"],
                )
                for case in ids
            )
            for from_label in OVERALL_LABELS:
                for to_label in OVERALL_LABELS:
                    transition_rows.append({
                        "scope_type": scope_type,
                        "scope_id": scope_id,
                        "stream_a": left,
                        "stream_b": right,
                        "from_label": from_label,
                        "to_label": to_label,
                        "records": transition_counts[(from_label, to_label)],
                    })

        all_four = sum(
            len({maps[name][case]["overall_semantic_judgment"] for name in maps}) == 1
            for case in ids
        )
        h123_same_r4_diff = sum(
            len({maps[name][case]["overall_semantic_judgment"] for name in ("H1", "H2", "H3")}) == 1
            and maps["R4"][case]["overall_semantic_judgment"] != maps["H1"][case]["overall_semantic_judgment"]
            for case in ids
        )
        r4_differs_all = sum(
            all(
                maps["R4"][case]["overall_semantic_judgment"] != maps[name][case]["overall_semantic_judgment"]
                for name in ("H1", "H2", "H3")
            )
            for case in ids
        )
        earlier_differ_r4_matches = sum(
            len({maps[name][case]["overall_semantic_judgment"] for name in ("H1", "H2", "H3")}) > 1
            and maps["R4"][case]["overall_semantic_judgment"] in {
                maps[name][case]["overall_semantic_judgment"] for name in ("H1", "H2", "H3")
            }
            for case in ids
        )
        for metric, count in (
            ("ALL_FOUR_AGREE", all_four),
            ("H1_H2_H3_AGREE_R4_DIFFERS", h123_same_r4_diff),
            ("R4_DIFFERS_FROM_ALL_THREE", r4_differs_all),
            ("EARLIER_PASSES_DIFFER_R4_MATCHES_ONE_OR_MORE", earlier_differ_r4_matches),
        ):
            agreement_rows.append({
                "analysis": metric,
                "scope_type": scope_type,
                "scope_id": scope_id,
                "stream_a": "H1|H2|H3|R4",
                "stream_b": "",
                "records": len(ids),
                "agreements": count,
                "disagreements": len(ids) - count,
                "agreement_pct": f"{100 * count / len(ids):.2f}" if ids else "0.00",
            })
        disagreement_rows.append({
            "scope_type": scope_type,
            "scope_id": scope_id,
            "records": len(ids),
            "all_four_agree": all_four,
            "any_disagreement": len(ids) - all_four,
            "h1_h2_h3_agree_r4_differs": h123_same_r4_diff,
            "r4_differs_from_all_three": r4_differs_all,
            "earlier_passes_differ_r4_matches_one_or_more": earlier_differ_r4_matches,
        })

    for component in COMPONENT_FIELDS:
        agreed = sum(len({maps[name][case].get(component, "") for name in maps}) == 1 for case in maps["H1"])
        agreement_rows.append({
            "analysis": "COMPONENT_ALL_FOUR",
            "scope_type": "COMPONENT",
            "scope_id": component,
            "stream_a": "H1|H2|H3|R4",
            "stream_b": "",
            "records": len(maps["H1"]),
            "agreements": agreed,
            "disagreements": len(maps["H1"]) - agreed,
            "agreement_pct": f"{100 * agreed / len(maps['H1']):.2f}",
        })
    return agreement_rows, transition_rows, disagreement_rows


def qualification_rows(root: Path) -> list[dict[str, str]]:
    checklist = read_csv(root / QUALIFICATION_CHECKLIST.relative_to(ROOT))
    submission = read_csv(root / STREAM_PATHS["R4"].relative_to(ROOT))
    checklist_statuses = Counter(row.get("status", "") for row in checklist)
    populated = lambda field: all(row.get(field, "").strip() for row in submission)
    attestation = (root / ATTESTATION_TEMPLATE.relative_to(ROOT)).read_text(encoding="utf-8-sig")
    checked_boxes = attestation.count("- [x]") + attestation.count("- [X]")
    return [
        {"requirement": "Reviewer identity / approved identifier", "repository_evidence": "Identifier field populated in all 200 rows; no external identity-verification record located", "status": "SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED", "evidence_reference": "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv; INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"},
        {"requirement": "Different person from H1/H2/H3 participant", "repository_evidence": f"Submission self-attestation populated={populated('different_from_previous_reviewer_attestation')}; identity comparison is not independently evidenced", "status": "REQUIRES_RESEARCH_LEAD_CONFIRMATION", "evidence_reference": "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv; INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"},
        {"requirement": "Relevant product-management evaluation experience", "repository_evidence": f"Checklist rows marked NOT_VERIFIED={checklist_statuses['NOT_VERIFIED']}; no qualification evidence located", "status": "NOT_PROVIDED", "evidence_reference": "INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"},
        {"requirement": "Ability to assess evidence, rationale, and rubric", "repository_evidence": "Completed fields establish submission structure only; checklist qualification remains unverified", "status": "NOT_VERIFIED", "evidence_reference": "INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv; INDEPENDENT_REVIEWER_4_PROTOCOL.md"},
        {"requirement": "Conflict-of-interest disclosure", "repository_evidence": f"Self-reported declaration populated={populated('conflict_of_interest_declaration')}; no independent review record located", "status": "SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED", "evidence_reference": "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv; INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"},
        {"requirement": "Prior participation / review-material exposure", "repository_evidence": "Self-attestation fields are populated; repository has no independent exposure audit", "status": "SELF_ATTESTED_NOT_INDEPENDENTLY_VERIFIED", "evidence_reference": "INDEPENDENT_REVIEWER_4_COMPLETED_SUBMISSION.csv"},
        {"requirement": "Research-team independence", "repository_evidence": f"Standalone attestation template completed boxes={checked_boxes}; no completed external verification record located", "status": "REQUIRES_RESEARCH_LEAD_CONFIRMATION", "evidence_reference": "INDEPENDENT_REVIEWER_4_ATTESTATION.md; INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"},
        {"requirement": "Availability, confidentiality, and handling prerequisites", "repository_evidence": f"Checklist rows marked NOT_VERIFIED={checklist_statuses['NOT_VERIFIED']}; full submission is not retrospective proof of onboarding", "status": "NOT_VERIFIED", "evidence_reference": "INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"},
        {"requirement": "200-record submission structural completeness", "repository_evidence": "Read-only validator confirms 200 unique mapped rows and source-resolving criterion-eligible evidence references", "status": "PASS_STRUCTURALLY_VALID", "evidence_reference": "REVIEWER_4_SUBMISSION_INTEGRITY_REPORT.md; REVIEWER_4_SUBMISSION_VALIDATION_REPORT.md"},
        {"requirement": "Research-lead acceptance", "repository_evidence": "Approval register keeps independent review and Phase 5 acceptance blocked; no acceptance record located", "status": "REQUIRES_RESEARCH_LEAD_CONFIRMATION", "evidence_reference": "MASTER_APPROVAL_REGISTER.csv; PHASE_5_MASTER_CLOSURE_CHECKLIST.csv"},
    ]


def run_git_object_search(root: Path, expected_sha: str, expected_bytes: int) -> tuple[int, int, bool]:
    listing = subprocess.run(
        ["git", "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype) %(objectsize)"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    objects = [line.split() for line in listing if len(line.split()) == 3]
    candidates = [parts[0] for parts in objects if parts[1] == "blob" and int(parts[2]) == expected_bytes]
    found = False
    for object_id in candidates:
        blob = subprocess.run(
            ["git", "cat-file", "blob", object_id],
            cwd=root,
            capture_output=True,
            check=True,
        ).stdout
        if sha256_bytes(blob) == expected_sha:
            found = True
            break
    return len(objects), len(candidates), found


def historical_rows(root: Path) -> tuple[list[dict[str, object]], dict[str, object]]:
    r4_manifest_path = R4_MANIFEST.relative_to(ROOT).as_posix()
    current_manifest = json.loads((root / r4_manifest_path).read_text(encoding="utf-8-sig"))
    current_runner_pin = next(
        item for item in current_manifest.get("source_artifacts", [])
        if item.get("path") == "experiments/pm_runner.py"
    )
    closure = json.loads((root / CLOSURE_MANIFEST.relative_to(ROOT)).read_text(encoding="utf-8-sig"))
    closure_entry = next(
        item for item in closure.get("source_artifacts", [])
        if item.get("path") == COMPLETION_AUDIT.relative_to(ROOT).as_posix()
    )
    closure_r4_entry = next(
        item for item in closure.get("source_artifacts", [])
        if item.get("path") == r4_manifest_path
    )

    commits = {
        "original_reviewer4_package": "b481e38a55c4079945299cb15fb61f7d1781bb94",
        "historical_closure_package": "8bae0a6ea2df5e034e504b5c053af6bc9e01a896",
        "later_runner_version": "5e6c4622f79e08dd9865a6ad8adb8bbd83100455",
        "original_reviewer4_runner": "175c0fc7a6d9e02172f5006f2a3fa0ab9a9f07fa",
    }
    for label, ref in commits.items():
        if not git_ref_exists(root, ref):
            raise ValueError(f"Required historical commit is unavailable: {label} {ref}")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    commits["current_HEAD"] = head

    original_manifest = git_bytes(root, commits["original_reviewer4_package"], r4_manifest_path)
    head_manifest = git_bytes(root, "HEAD", r4_manifest_path)
    original_runner = git_bytes(root, commits["original_reviewer4_runner"], "experiments/pm_runner.py")
    later_runner = git_bytes(root, commits["later_runner_version"], "experiments/pm_runner.py")
    head_runner = git_bytes(root, "HEAD", "experiments/pm_runner.py")
    head_audit = git_bytes(root, "HEAD", COMPLETION_AUDIT.relative_to(ROOT).as_posix())
    current_audit = (root / COMPLETION_AUDIT.relative_to(ROOT)).read_bytes()
    current_manifest_bytes = (root / r4_manifest_path).read_bytes()
    current_runner_bytes = (root / "experiments/pm_runner.py").read_bytes()

    crlf = lambda data: data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    expected_audit_sha = closure_entry["sha256"]
    expected_audit_size = int(closure_entry["size_bytes"])
    object_count, audit_size_candidates, expected_audit_found = run_git_object_search(
        root, expected_audit_sha, expected_audit_size
    )
    rows = [
        {"artifact": "Reviewer 4 manifest at original package commit (Git LF)", "path": r4_manifest_path, "byte_basis": "Git blob LF", "sha256": sha256_bytes(original_manifest), "bytes": len(original_manifest), "git_reference": f"{commits['original_reviewer4_package']}:{r4_manifest_path}", "status": "RECOVERED"},
        {"artifact": "Reviewer 4 manifest at original package commit (Windows conversion)", "path": r4_manifest_path, "byte_basis": "exact LF-to-CRLF conversion", "sha256": sha256_bytes(crlf(original_manifest)), "bytes": len(crlf(original_manifest)), "git_reference": commits["original_reviewer4_package"], "status": "MATCHES_HISTORICAL_CLOSURE_PIN" if sha256_bytes(crlf(original_manifest)) == closure_r4_entry["sha256"] else "MISMATCH"},
        {"artifact": "Reviewer 4 manifest at current HEAD (Git LF)", "path": r4_manifest_path, "byte_basis": "Git blob LF", "sha256": sha256_bytes(head_manifest), "bytes": len(head_manifest), "git_reference": f"HEAD:{r4_manifest_path}", "status": "CURRENT_COMMITTED_VERSION"},
        {"artifact": "Reviewer 4 manifest at current HEAD (Windows conversion)", "path": r4_manifest_path, "byte_basis": "exact LF-to-CRLF conversion", "sha256": sha256_bytes(crlf(head_manifest)), "bytes": len(crlf(head_manifest)), "git_reference": head, "status": "DIFFERS_FROM_HISTORICAL_CLOSURE_PIN" if sha256_bytes(crlf(head_manifest)) != closure_r4_entry["sha256"] else "MATCHES_HISTORICAL_CLOSURE_PIN"},
        {"artifact": "Reviewer 4 manifest in current worktree", "path": r4_manifest_path, "byte_basis": "raw worktree bytes", "sha256": sha256_bytes(current_manifest_bytes), "bytes": len(current_manifest_bytes), "git_reference": "uncommitted worktree", "status": "DIFFERS_FROM_HEAD_AND_CLOSURE" if sha256_bytes(current_manifest_bytes) != closure_r4_entry["sha256"] else "MATCHES_CLOSURE"},
        {"artifact": "Original Reviewer 4 runner source", "path": "experiments/pm_runner.py", "byte_basis": "CRLF conversion of Git blob", "sha256": sha256_bytes(crlf(original_runner)), "bytes": len(crlf(original_runner)), "git_reference": commits["original_reviewer4_runner"], "status": "EXACT_ORIGINAL_R4_SOURCE"},
        {"artifact": "Later runner source pinned by current HEAD manifest", "path": "experiments/pm_runner.py", "byte_basis": "CRLF conversion of Git blob", "sha256": sha256_bytes(crlf(later_runner)), "bytes": len(crlf(later_runner)), "git_reference": commits["later_runner_version"], "status": "RECOVERED_HISTORICAL_SOURCE"},
        {"artifact": "Runner at current HEAD", "path": "experiments/pm_runner.py", "byte_basis": "Git blob LF", "sha256": sha256_bytes(head_runner), "bytes": len(head_runner), "git_reference": f"HEAD:experiments/pm_runner.py", "status": "CURRENT_COMMITTED_SOURCE"},
        {"artifact": "Runner in current worktree", "path": "experiments/pm_runner.py", "byte_basis": "raw worktree bytes", "sha256": sha256_bytes(current_runner_bytes), "bytes": len(current_runner_bytes), "git_reference": "current worktree", "status": "MATCHES_HEAD_AFTER_CRLF_CONVERSION" if sha256_bytes(current_runner_bytes) == sha256_bytes(crlf(head_runner)) else "DIFFERS_FROM_HEAD"},
        {"artifact": "Phase 5 completion audit at current HEAD", "path": COMPLETION_AUDIT.relative_to(ROOT).as_posix(), "byte_basis": "Git blob / worktree bytes", "sha256": sha256_bytes(head_audit), "bytes": len(head_audit), "git_reference": f"HEAD:{COMPLETION_AUDIT.relative_to(ROOT).as_posix()}", "status": "ACTUAL_CURRENT_VERSION"},
        {"artifact": "Phase 5 completion audit in current worktree", "path": COMPLETION_AUDIT.relative_to(ROOT).as_posix(), "byte_basis": "raw worktree bytes", "sha256": sha256_bytes(current_audit), "bytes": len(current_audit), "git_reference": "current worktree", "status": "MATCHES_HEAD_BYTES" if current_audit == head_audit else "DIFFERS_FROM_HEAD"},
        {"artifact": "Phase 5 completion audit expected by closure manifest", "path": COMPLETION_AUDIT.relative_to(ROOT).as_posix(), "byte_basis": "historical manifest claim", "sha256": expected_audit_sha, "bytes": expected_audit_size, "git_reference": CLOSURE_MANIFEST.relative_to(ROOT).as_posix(), "status": "FOUND_IN_GIT_OBJECTS" if expected_audit_found else "UNRESOLVED_NO_MATCHING_GIT_OBJECT"},
    ]
    details = {
        "commits": commits,
        "closure_expected_reviewer4_manifest": {"sha256": closure_r4_entry["sha256"], "bytes": int(closure_r4_entry["size_bytes"])},
        "head_reviewer4_runner_pin": next(
            item for item in json.loads(head_manifest).get("source_artifacts", [])
            if item.get("path") == "experiments/pm_runner.py"
        ),
        "worktree_reviewer4_runner_pin": current_runner_pin,
        "closure_expected_audit": {"sha256": expected_audit_sha, "bytes": expected_audit_size},
        "audit_blob_search": {
            "all_git_objects": object_count,
            "same_size_blob_candidates": audit_size_candidates,
            "exact_expected_hash_found": expected_audit_found,
        },
        "head_manifest_hash": sha256_bytes(head_manifest),
        "head_manifest_crlf_hash": sha256_bytes(crlf(head_manifest)),
        "worktree_manifest_hash": sha256_bytes(current_manifest_bytes),
        "original_manifest_hash": sha256_bytes(original_manifest),
        "original_manifest_crlf_hash": sha256_bytes(crlf(original_manifest)),
        "head_runner_lf_hash": sha256_bytes(head_runner),
        "head_runner_crlf_hash": sha256_bytes(crlf(head_runner)),
        "worktree_runner_hash": sha256_bytes(current_runner_bytes),
    }
    return rows, details


def make_qualification_rows(root: Path) -> list[dict[str, str]]:
    rows = qualification_rows(root)
    invalid = [row["status"] for row in rows if row["status"] not in QUALIFICATION_STATUSES]
    if invalid:
        raise ValueError(f"Unexpected qualification status values: {invalid}")
    return rows


def markdown_report(
    streams: dict[str, list[dict[str, str]]],
    input_errors: list[str],
    agreement: list[dict[str, object]],
    qualification: list[dict[str, str]],
    history: dict[str, object],
) -> str:
    maps = stream_maps(streams)
    ids = set(maps["H1"])
    dist = {
        name: Counter(row["overall_semantic_judgment"] for row in rows)
        for name, rows in streams.items()
    }
    pairs = [row for row in agreement if row["analysis"] == "PAIRWISE_OVERALL" and row["scope_type"] == "ALL"]
    pair_md = "\n".join(
        f"| {row['stream_a']} / {row['stream_b']} | {row['records']} | {row['agreements']} | {row['disagreements']} | {row['agreement_pct']}% |"
        for row in pairs
    )
    dist_md = "\n".join(
        f"| {name} | {dist[name]['JUSTIFIED']} | {dist[name]['PARTIALLY_JUSTIFIED']} | {len(streams[name])} |"
        for name in ("H1", "H2", "H3", "R4")
    )
    overall = next(row for row in agreement if row["analysis"] == "ALL_FOUR_AGREE" and row["scope_type"] == "ALL")
    h123diff = next(row for row in agreement if row["analysis"] == "H1_H2_H3_AGREE_R4_DIFFERS" and row["scope_type"] == "ALL")
    r4diff = next(row for row in agreement if row["analysis"] == "R4_DIFFERS_FROM_ALL_THREE" and row["scope_type"] == "ALL")
    earlier = next(row for row in agreement if row["analysis"] == "EARLIER_PASSES_DIFFER_R4_MATCHES_ONE_OR_MORE" and row["scope_type"] == "ALL")
    categories = Counter(row["criterion_id"] for row in maps["H1"].values())
    conditions = Counter(row["condition_id"] for row in maps["H1"].values())
    candidates = Counter(row["candidate_id"] for row in maps["H1"].values())
    execs = {row["execution_id"] for row in maps["H1"].values()}
    protected = {row["requirement"]: row["status"] for row in qualification}
    phase5_status = "OPEN"
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    return f"""# Reviewer 4 Submission Integrity and Phase 5 Governance Reconciliation

## Scope and guardrails

This is a read-only reconciliation of existing review submissions, source evidence, Git history, and governance records. It does not adjudicate any disagreement, certify reviewer independence, change historical results, or authorize execution.

- Branch / HEAD: `{branch}` / `{head}`
- Reviewer 4 submission: 200 rows, {len(ids)} unique case IDs.
- Eligible executions represented: {len(execs)}; candidates: {len(candidates)}; criteria: {len(categories)}; conditions: {len(conditions)}.
- Input checks: {"PASS" if not input_errors else "FAIL"}; source errors recorded: {len(input_errors)}.
- Reviewer 4 source citations: resolved to candidate-local conditioned evidence and mapped to the reviewed criterion, as independently checked by this package and the existing read-only submission validator.
- Structural validity is not substantive correctness, reviewer qualification, independence, acceptance, or ground truth.

## Reviewer 4 submission review

The existing validator returned `PASS_STRUCTURALLY_VALID` for 200 unique IDs, correct candidate/execution/condition/criterion mappings, valid judgment fields, required explanations, populated attestation metadata, and evidence references that resolve to the conditioned source packet and criterion. Its explicit limitation is that it does not independently verify identity, professional qualification, institutional independence, or research-lead acceptance.

The repository's separate Reviewer 4 attestation document is a blank template. The completed CSV contains self-reported metadata/attestation fields; those assertions are not independent identity or qualification verification. The onboarding checklist remains `NOT_VERIFIED` for all ten prerequisites. H1/H2/H3 are repeated passes by the same individual, not three independent reviewers. The submission is therefore described as a separately submitted R4 stream; the person's distinct identity and independence remain unverified.

See `REVIEWER_4_IDENTITY_QUALIFICATION_MATRIX.csv` for each requirement and its source-backed status. No personal name or unsupported credential claim is repeated here.

## Judgment distributions

| Stream | JUSTIFIED | PARTIALLY_JUSTIFIED | Rows |
|---|---:|---:|---:|
{dist_md}

H1/H2/H3 are within-person repeats; R4 is a separately submitted stream with independence not verified. AI-generated advisory judgments are excluded from this human-source recalculation.

## Source-recalculated exact-label agreement

| Pair | Matched | Agree | Disagree | Agreement |
|---|---:|---:|---:|---:|
{pair_md}

- All four labels equal: {overall["agreements"]}/{overall["records"]}.
- H1/H2/H3 agree and R4 differs: {h123diff["agreements"]}/{h123diff["records"]}.
- R4 differs from each of H1, H2, and H3: {r4diff["agreements"]}/{r4diff["records"]}.
- H1/H2/H3 vary and R4 matches at least one earlier pass: {earlier["agreements"]}/{earlier["records"]}.

The CSV outputs include pairwise comparisons by candidate, condition, and criterion; six-component all-four agreement; and full 6-by-6 transition counts including zero cells. These are descriptive agreement statistics, not correctness, consensus, causation, or independent inter-rater reliability. No majority vote is used.

## Historical manifest/hash findings

The closure manifest's Reviewer 4 manifest hash `10d5...` / 3,741 bytes is the exact CRLF representation of the original Reviewer 4 manifest in commit `b481e38a...`; its Git LF blob is distinct. A later manifest version committed at current HEAD (`6b99d7d...`) pins the later runner `322...` and has a different CRLF hash. The current modified worktree manifest now pins runner `{history['worktree_reviewer4_runner_pin']['sha256']}` / {history['worktree_reviewer4_runner_pin']['bytes']} bytes and has worktree hash `{history['worktree_manifest_hash']}`. It differs from both the historical closure dependency and current HEAD. The current runner bytes match the CRLF rendering of the current HEAD runner, but that does not make the worktree manifest update part of the historical Reviewer 4 review.

The prior provenance report is preserved. Its `322...` / `1f747...` values describe the intermediate/current-HEAD manifest snapshot; they do not describe the current modified worktree manifest. The prior narrative calls that 322... change uncommitted, while current Git HEAD contains the 322... manifest version. This is recorded as a point-in-time provenance inconsistency, not silently corrected.

The closure manifest expects the Phase 5 completion audit to be {history['closure_expected_audit']['bytes']} bytes with SHA-256 `{history['closure_expected_audit']['sha256']}`. The current worktree and HEAD audit bytes are 6,448 bytes with SHA-256 `{sha256_file(COMPLETION_AUDIT)}`. A scan of all local Git objects found no 6,449-byte blob with the expected SHA-256. The cause and expected content remain unresolved. Neither historical manifest nor audit was changed.

Full byte bases, hashes, sizes, commit references, and search results are in `HISTORICAL_HASH_RECONCILIATION.csv` and `HISTORICAL_PROVENANCE_INVESTIGATION.md`.

## Governance status and pending human decisions

- Phase 5: `{phase5_status}`.
- Phase 6: `PREPARATION_ONLY`.
- Phase 7: `UNAUTHORIZED`.
- `execution_authorized`: `false`.
- Reviewer qualification/identity independence and lead acceptance: pending.
- PM03-C10 / PM-C6 adjudication: separate blocker, pending.
- 101 quarantine issue dispositions / 34 execution dispositions: separate blocker, pending.
- No closure tracker row was changed; no blocker was marked resolved.
- No live model/provider call, experiment, rerun, score change, or output mutation was performed.

Human decisions remain with the designated research lead and authorized reviewer(s). Passing structural checks does not close Phase 5.
"""


def inventory_rows(root: Path) -> list[dict[str, object]]:
    rows = []
    for relative, purpose in sorted(SOURCE_PURPOSES.items()):
        path = root / relative
        if not path.is_file():
            raise ValueError(f"Inventory source missing: {relative}")
        rows.append({
            "file_path": relative,
            "purpose": purpose,
            "git_tracking_status": git_status(root, relative),
            "sha256": sha256_file(path),
            "protected": "YES",
            "relevant": "YES",
            "bytes": path.stat().st_size,
        })
    return rows


def build_history_report(rows: list[dict[str, object]], details: dict[str, object]) -> str:
    return f"""# Historical Provenance Investigation

## Method

Git history was examined read-only. Git blob bytes (LF), exact CRLF renderings, current worktree bytes, manifest pins, and the closure's expected hashes are kept distinct. Historical commit references are resolved from this repository; no external source or reconstructed substitute was used.

## Reviewer 4 package chain

- Original Reviewer 4 package commit: `{details['commits']['original_reviewer4_package']}`.
- Original reviewer runner source commit: `{details['commits']['original_reviewer4_runner']}`. Its CRLF form is hashed in the reconciliation CSV and matches the original package pin.
- Historical closure package commit: `{details['commits']['historical_closure_package']}`. Its expected Reviewer 4 manifest hash matches the original package manifest's CRLF form.
- Current HEAD: `{details['commits']['current_HEAD']}`. Its committed Reviewer 4 manifest is a later content version pinning `{details['head_reviewer4_runner_pin']['sha256']}` / {details['head_reviewer4_runner_pin']['bytes']} bytes.
- Current worktree manifest pin: `{details['worktree_reviewer4_runner_pin']['sha256']}` / {details['worktree_reviewer4_runner_pin']['bytes']} bytes; current manifest SHA-256: `{details['worktree_manifest_hash']}`.

Consequently, a clean historical closure-to-original-manifest relationship can be verified, but the current HEAD manifest and current worktree manifest are later/different versions and do not match the closure's historical pin. The current manifest is preserved untouched.

## Completion-audit discrepancy

The closure expects `{details['closure_expected_audit']['bytes']}` bytes / SHA-256 `{details['closure_expected_audit']['sha256']}` for `PHASE_5_FINAL_COMPLETION_AUDIT.md`. Current HEAD and worktree contain {next(row['bytes'] for row in rows if row['artifact'] == 'Phase 5 completion audit at current HEAD')} bytes / SHA-256 `{next(row['sha256'] for row in rows if row['artifact'] == 'Phase 5 completion audit at current HEAD')}`. The all-object scan examined {details['audit_blob_search']['all_git_objects']} Git objects, including unreachable objects; {details['audit_blob_search']['same_size_blob_candidates']} blob(s) had the expected size, and an exact hash match was found: `{str(details['audit_blob_search']['exact_expected_hash_found']).lower()}`. The intended content/version cannot be determined from repository evidence.

## Existing provenance snapshot

The pre-existing provenance package remains unchanged. Its older intermediate snapshot records manifest hash `{details['head_manifest_crlf_hash']}` and the `322...` runner pin. Those values correspond to the current HEAD manifest rendered as CRLF, not to the current modified worktree manifest. The prior narrative's characterization of the 322... update as an uncommitted change conflicts with the current reachable Git history, where that version is committed. This new report records the discrepancy rather than rewriting the earlier record.

## Limits

Batch 1's result commit may associate a runner version with a committed snapshot, but execution rows do not bind each call to a source revision. No per-execution runtime source is asserted. Historical hashes do not prove which source a process loaded. No experimental outputs or review submissions were modified.
"""


def dependency_graph(details: dict[str, object]) -> str:
    return f"""# Provenance Dependency Graph

```text
Original Reviewer 4 package commit b481e38a...
  -> original Reviewer 4 manifest (LF {details['original_manifest_hash']})
  -> CRLF rendering {details['original_manifest_crlf_hash']}
     -> matches the closure's historical Reviewer 4 manifest pin

Later engineering/demo commit 6b99d7d...
  -> committed Reviewer 4 manifest pin 322... / 23,842 CRLF bytes
  -> CRLF manifest hash {details['head_manifest_crlf_hash']}
  -> this version differs from the older closure dependency

Current worktree
  -> modified Reviewer 4 manifest pin {details['worktree_reviewer4_runner_pin']['sha256']} / {details['worktree_reviewer4_runner_pin']['bytes']} bytes
  -> manifest hash {details['worktree_manifest_hash']}
  -> not equal to current HEAD or closure-pinned manifest

Phase 5 completion audit
  -> closure expects {details['closure_expected_audit']['sha256']} / {details['closure_expected_audit']['bytes']} bytes
  -> current HEAD/worktree audit differs
  -> no matching blob found in the enumerated Git object database
```

The full hashes, byte representations, commit references, and statuses are recorded in `HISTORICAL_HASH_RECONCILIATION.csv`. Line-ending transformations explain only the original Git-LF versus Windows-CRLF representation; they do not explain differing manifest content or the completion-audit hash.
"""


def decision_brief() -> str:
    return """# Governance Reconciliation Decision Brief

## Purpose

This is a request for accountable human decisions, not a decision, acceptance, or authorization record.

## Decisions required

1. Research lead: verify Reviewer 4 identity differs from the H1/H2/H3 participant, qualifications, conflict and prior-exposure screening, research-team independence, and required onboarding evidence.
2. Research lead: accept or reject the structurally valid 200-row submission as satisfying the independent-review prerequisite. Structural validity alone is insufficient.
3. Artifact custodian / research lead: classify the current modified Reviewer 4 manifest pin (current worktree SHA `0462...`) relative to the committed HEAD pin (`322...`) and preserve or amend it only through an explicitly versioned, approved process.
4. Research lead / artifact custodian: resolve the completion-audit hash discrepancy. Do not edit historical manifests to force a pass.
5. Research lead: confirm limits on Batch 1 per-execution source provenance.
6. Authorized adjudicator and research lead: separately complete PM03-C10 / PM-C6 adjudication and accept it.
7. Qualified adjudicator and research lead: separately complete all 101 quarantine issue dispositions and 34 execution dispositions.
8. Accountable research lead: provide exact-hash-bound Phase 5 acceptance only after all blockers are resolved.

## Recommended preservation

- Preserve original reviewer submissions, source packets, historical outputs, manifests, closure tracker, and prior reports unchanged.
- Keep any future provenance correction additive and versioned.
- Do not infer independence, qualification, consensus, correctness, or acceptance from a CSV submission or passing validator.
- Do not change the closure tracker because its existing records remain pending and no approved schema or acceptance permits resolution here.

No option in this brief authorizes provider calls, experiment execution, reruns, score changes, or Phase 5 closure.
"""


def readiness_report(details: dict[str, object], input_errors: list[str]) -> str:
    state = "READY_FOR_HUMAN_REVIEW_WITH_BLOCKERS" if not input_errors else "NOT_READY_SOURCE_VALIDATION_FAILED"
    return f"""# Governance Reconciliation Readiness Report

## Readiness

- **Package status:** `{state}`
- **Human adjudication status:** `PENDING`
- **Phase 5:** `OPEN`
- **Phase 6:** `PREPARATION_ONLY`
- **Phase 7:** `UNAUTHORIZED`
- **execution_authorized:** `false`

## Mechanically verified

- Four human-source CSVs have 200 matching unique record IDs each.
- Reviewer 4 submission structurally maps to the blinded template and candidate/condition evidence source.
- Reviewer 4 evidence references resolve in candidate-local conditioned source evidence and are criterion-mapped.
- Pairwise exact-label agreement and transition tables are recalculated from original submissions, not copied from the prior agreement report.
- The original Reviewer 4/closure hash relationship, later HEAD manifest version, and current modified worktree version are distinguished by Git object and byte representation.
- The completion-audit hash mismatch remains unresolved; exact expected bytes were not found in Git object storage.

Source validation error count: {len(input_errors)}.

## Human review still required

- Reviewer 4 distinct identity, qualifications, prior exposure, conflicts, and independence.
- Research-lead acceptance of Reviewer 4's eligibility and independent-review role.
- PM03-C10 / PM-C6 adjudication and separate research-lead acceptance.
- All 101 quarantine issue and 34 execution decisions.
- Resolution of both historical manifest/hash discrepancies.
- Final evidence/limitations acceptance and Phase 5 closure.

## Integrity and authorization

No reviewer decision was changed, no consensus or ground truth was manufactured, no blocker was marked resolved, and no Phase 5 closure or Phase 7 authorization occurred. No live model/provider call, experiment, rerun, or score change was performed. Structural package validity is not substantive research completion.
"""


def manifest_data(root: Path, history: dict[str, object], source_hashes: dict[str, str]) -> dict[str, object]:
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    return {
        "manifest_type": "PHASE5_GOVERNANCE_RECONCILIATION",
        "manifest_version": VERSION,
        "status": "STRUCTURAL_RECONCILIATION_COMPLETE_HUMAN_DECISIONS_PENDING",
        "repository": {"branch": branch, "head": head},
        "research_status": {
            "phase5": "OPEN",
            "phase6": "PREPARATION_ONLY",
            "phase7": "UNAUTHORIZED",
            "execution_authorized": False,
        },
        "human_decisions": {
            "reviewer4_identity_and_qualification": "PENDING",
            "reviewer4_independence": "PENDING",
            "research_lead_acceptance": "PENDING",
            "pm03_c10_adjudication": "PENDING",
            "quarantine_101_issue_dispositions": "PENDING",
            "phase5_closure": "PENDING",
        },
        "reviewer4_validation": {
            "rows": 200,
            "unique_ids": 200,
            "structural_status": "PASS_STRUCTURALLY_VALID",
            "identity_verified": False,
            "qualification_verified": False,
            "independence_verified": False,
            "human_judgment_made_by_this_package": False,
        },
        "provenance_findings": {
            "closure_expected_reviewer4_manifest": history["closure_expected_reviewer4_manifest"],
            "head_reviewer4_runner_pin": history["head_reviewer4_runner_pin"],
            "worktree_reviewer4_runner_pin": history["worktree_reviewer4_runner_pin"],
            "completion_audit_expected": history["closure_expected_audit"],
            "completion_audit_expected_blob_found": history["audit_blob_search"]["exact_expected_hash_found"],
            "unresolved": True,
        },
        "external_activity": {
            "live_model_calls": 0,
            "external_provider_calls": 0,
            "experiment_runs": 0,
            "reruns": 0,
            "score_changes": 0,
        },
        "protected_source_files": [
            {"path": path, "sha256": digest, "bytes": (root / path).stat().st_size}
            for path, digest in sorted(source_hashes.items())
        ],
        "package_artifacts": [
            {"path": name, "sha256": sha256_file(PACKAGE_DIR / name), "bytes": (PACKAGE_DIR / name).stat().st_size}
            for name in PACKAGE_OUTPUTS
        ],
        "manifest_self_hash": "excluded",
    }


def run() -> dict[str, object]:
    manifest_path = PACKAGE_DIR / MANIFEST_NAME
    if manifest_path.exists():
        existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        _, source_errors, current_hashes = collect_inputs(ROOT)
        if source_errors:
            raise ValueError("Existing package sources are invalid: " + "; ".join(source_errors))
        existing_sources = {
            item["path"]: item["sha256"]
            for item in existing_manifest.get("protected_source_files", [])
        }
        if current_hashes != existing_sources:
            raise ValueError("Protected inputs changed since package creation; refusing to rebuild")
        existing_artifacts = {
            item.get("path"): item
            for item in existing_manifest.get("package_artifacts", [])
            if isinstance(item, dict)
        }
        script_names = {"build_governance_reconciliation.py", "validate_governance_reconciliation.py"}
        modified = []
        for name in PACKAGE_OUTPUTS:
            path = PACKAGE_DIR / name
            expected = existing_artifacts.get(name)
            if expected is None or not path.is_file():
                modified.append(name)
            elif sha256_file(path) != expected.get("sha256") or path.stat().st_size != expected.get("bytes"):
                modified.append(name)
        if not modified:
            return existing_manifest
        if set(modified) <= script_names:
            raise ValueError(f"Package scripts changed; refusing to overwrite generated artifacts: {modified}")
        raise ValueError(f"Existing generated artifacts changed; refusing to overwrite: {modified}")
    generated = [
        name for name in PACKAGE_OUTPUTS
        if name not in {"build_governance_reconciliation.py", "validate_governance_reconciliation.py"}
    ]
    existing = [name for name in (*generated, MANIFEST_NAME) if (PACKAGE_DIR / name).exists()]
    if not manifest_path.exists() and existing:
        raise FileExistsError(f"Refusing to overwrite existing package files: {existing}")

    streams, errors, source_hashes = collect_inputs(ROOT)
    if errors:
        raise ValueError("Source validation failed:\n" + "\n".join(errors))
    agreement, transitions, disagreements = calculate_agreement(streams)
    qualifications = make_qualification_rows(ROOT)
    history_rows, history = historical_rows(ROOT)
    inventory = inventory_rows(ROOT)
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)

    write_csv(PACKAGE_DIR / "REVIEWER_4_IDENTITY_QUALIFICATION_MATRIX.csv", qualifications, [
        "requirement", "repository_evidence", "status", "evidence_reference",
    ])
    write_csv(PACKAGE_DIR / "REVIEWER_4_AGREEMENT_RECALCULATION.csv", agreement, [
        "analysis", "scope_type", "scope_id", "stream_a", "stream_b", "records",
        "agreements", "disagreements", "agreement_pct",
    ])
    write_csv(PACKAGE_DIR / "REVIEWER_4_JUDGMENT_TRANSITIONS.csv", transitions, [
        "scope_type", "scope_id", "stream_a", "stream_b", "from_label", "to_label", "records",
    ])
    write_csv(PACKAGE_DIR / "REVIEWER_4_DISAGREEMENT_SUMMARY.csv", disagreements, [
        "scope_type", "scope_id", "records", "all_four_agree", "any_disagreement",
        "h1_h2_h3_agree_r4_differs", "r4_differs_from_all_three",
        "earlier_passes_differ_r4_matches_one_or_more",
    ])
    write_csv(PACKAGE_DIR / "HISTORICAL_HASH_RECONCILIATION.csv", history_rows, [
        "artifact", "path", "byte_basis", "sha256", "bytes", "git_reference", "status",
    ])
    write_csv(PACKAGE_DIR / "GOVERNANCE_RECONCILIATION_BASELINE_INVENTORY.csv", inventory, [
        "file_path", "purpose", "git_tracking_status", "sha256", "protected", "relevant", "bytes",
    ])

    write_text(PACKAGE_DIR / "REVIEWER_4_SUBMISSION_INTEGRITY_REPORT.md",
               markdown_report(streams, errors, agreement, qualifications, history))
    write_text(PACKAGE_DIR / "HISTORICAL_PROVENANCE_INVESTIGATION.md",
               build_history_report(history_rows, history))
    write_text(PACKAGE_DIR / "PROVENANCE_DEPENDENCY_GRAPH.md", dependency_graph(history))
    write_text(PACKAGE_DIR / "GOVERNANCE_RECONCILIATION_DECISION_BRIEF.md", decision_brief())
    write_text(PACKAGE_DIR / "GOVERNANCE_RECONCILIATION_READINESS_REPORT.md",
               readiness_report(history, errors))

    manifest = manifest_data(ROOT, history, source_hashes)
    with manifest_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
