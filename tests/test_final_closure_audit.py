import csv
import json
import shutil
from pathlib import Path

from docs.research_redesign.phase_5.final_closure_audit.validate_final_closure_audit import (
    ALLOWED_STATUSES,
    MANIFEST_NAME,
    PACKAGE_RELATIVE,
    validate,
)


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / PACKAGE_RELATIVE


def _copy_audit_tree(tmp_path):
    manifest = json.loads((PACKAGE / MANIFEST_NAME).read_text(encoding="utf-8"))
    target = tmp_path
    for source in manifest["source_artifacts"]:
        source_path = ROOT / source["path"]
        target_path = target / source["path"]
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)
    for artifact in manifest["generated_artifacts"]:
        source_path = ROOT / artifact["path"]
        target_path = target / artifact["path"]
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)
    manifest_target = target / PACKAGE_RELATIVE / MANIFEST_NAME
    manifest_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PACKAGE / MANIFEST_NAME, manifest_target)
    return target


def test_current_source_evidence_is_not_ready_and_all_decisions_remain_pending():
    result = validate(ROOT)

    assert result["valid"]
    assert result["status"] == "NOT_READY_BLOCKERS_REMAIN"
    assert result["source_state"]["checklist_pending"] == 4
    assert result["source_state"]["reviewer4_unverified"] == 10
    assert result["source_state"]["quarantine_issues"] == 101
    assert result["source_state"]["quarantine_executions"] == 34
    assert result["source_state"]["quarantine_decisions_completed"] == 0


def test_validator_enforces_exact_three_status_vocabulary():
    assert ALLOWED_STATUSES == {
        "READY_FOR_RESEARCH_LEAD_ACCEPTANCE",
        "NOT_READY_BLOCKERS_REMAIN",
        "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS",
    }


def test_missing_closure_requirement_source_is_indeterminate(tmp_path):
    copied = _copy_audit_tree(tmp_path)
    checklist = copied / "docs/research_redesign/phase_5/closure/PHASE_5_MASTER_CLOSURE_CHECKLIST.csv"
    checklist.unlink()

    result = validate(copied)

    assert not result["valid"]
    assert result["status"] == "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS"
    assert any("missing" in error.lower() for error in result["errors"])


def test_changed_protected_source_hash_is_indeterminate(tmp_path):
    copied = _copy_audit_tree(tmp_path)
    reviewer = copied / "docs/research_redesign/human_review/phase_5/independent_reviewer_4/INDEPENDENT_REVIEWER_4_ONBOARDING_CHECKLIST.csv"
    reviewer.write_text(reviewer.read_text(encoding="utf-8-sig") + "\n", encoding="utf-8")

    result = validate(copied)

    assert not result["valid"]
    assert result["status"] == "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS"
    assert any("hash/size mismatch" in error for error in result["errors"])


def test_fabricated_quarantine_decision_is_not_accepted(tmp_path):
    copied = _copy_audit_tree(tmp_path)
    register = copied / "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package/QUARANTINE_DISPOSITION_MASTER_REGISTER.csv"
    with register.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
        headers = list(rows[0])
    rows[0]["disposition"] = "ACCEPTED"
    with register.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    result = validate(copied)

    assert not result["valid"]
    assert result["status"] == "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS"
    assert any("decision" in error.lower() or "hash/size mismatch" in error for error in result["errors"])


def test_fabricated_research_lead_acceptance_is_not_accepted(tmp_path):
    copied = _copy_audit_tree(tmp_path)
    template = copied / PACKAGE_RELATIVE / "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_TEMPLATE.md"
    template.write_text(
        template.read_text(encoding="utf-8").replace("Decision (one permitted label):  \n", "Decision (one permitted label): ACCEPT\n"),
        encoding="utf-8",
    )

    result = validate(copied)

    assert not result["valid"]
    assert result["status"] == "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS"
    assert any("hash/size mismatch" in error or "not blank" in error for error in result["errors"])


def test_manifest_cannot_claim_ready_while_human_blockers_remain(tmp_path):
    copied = _copy_audit_tree(tmp_path)
    manifest_path = copied / PACKAGE_RELATIVE / MANIFEST_NAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["package_status"] = "READY_FOR_RESEARCH_LEAD_ACCEPTANCE"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    result = validate(copied)

    assert not result["valid"]
    assert result["status"] == "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS"
    assert any("does not match source-derived" in error for error in result["errors"])


def test_changed_package_artifact_hash_is_indeterminate(tmp_path):
    copied = _copy_audit_tree(tmp_path)
    report = copied / PACKAGE_RELATIVE / "PHASE_5_FINAL_CLOSURE_READINESS_REPORT.md"
    report.write_text(report.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")

    result = validate(copied)

    assert not result["valid"]
    assert result["status"] == "INDETERMINATE_SOURCE_OR_GOVERNANCE_GAPS"
    assert any("Generated artifact hash/size mismatch" in error for error in result["errors"])
