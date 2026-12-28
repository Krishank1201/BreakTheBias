import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase5_closure_package as package
import validate_phase5_closure_package as validator
from tests.helpers.protected_artifacts import ProtectedArtifactGuard


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase5ClosurePackageTests(unittest.TestCase):
    def test_exact_issue_execution_and_blocker_coverage(self):
        source = read_rows(validator.QUARANTINE_PACKET)
        index = read_rows(validator.QUARANTINE_INDEX)
        consolidated = read_rows(package.OUT / "PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv")
        checklist = read_rows(package.OUT / "PHASE_5_MASTER_CLOSURE_CHECKLIST.csv")
        issue_ids = [item for row in consolidated for item in row["issue_ids"].split(";") if item]
        self.assertEqual(len(source), 101)
        self.assertEqual(len(set(row["quarantine_issue_id"] for row in source)), 101)
        self.assertEqual(len(index), 34)
        self.assertEqual(len(consolidated), 34)
        self.assertEqual(len(issue_ids), 101)
        self.assertEqual(len(set(issue_ids)), 101)
        self.assertEqual(set(issue_ids), {row["quarantine_issue_id"] for row in source})
        self.assertEqual(len(checklist), 4)

    def test_all_human_decision_fields_remain_blank(self):
        consolidated = read_rows(package.OUT / "PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv")
        fields = [
            "shared_execution_final_disposition",
            "final_decision_explanation",
            "decision_maker",
            "decision_date",
            "approval_reference",
            "recovery_conditions",
        ]
        for row in consolidated:
            for field in fields:
                self.assertEqual(row[field], "")
        checklist = read_rows(package.OUT / "PHASE_5_MASTER_CLOSURE_CHECKLIST.csv")
        for row in checklist:
            self.assertEqual(row["status"], "PENDING")
            self.assertEqual(row["approval_field"], "")
            self.assertEqual(row["completion_date"], "")

    def test_source_artifacts_unchanged(self):
        guard = ProtectedArtifactGuard(
            ROOT,
            [
                "docs/research_redesign/phase_5/adjudication/PHASE_5_PENDING_ADJUDICATION_FORM.csv",
                "docs/research_redesign/phase_5/adjudication/PM03_C10_PMC6_ADJUDICATION_PACKET.md",
                "docs/research_redesign/phase_5/quarantine_forensic_investigation/QUARANTINE_FORENSIC_MANIFEST.json",
                "docs/research_redesign/phase_5/quarantine_adjudication/QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv",
                "docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json",
            ],
        )
        guard.snapshot()
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_out = Path(tmp_dir)
            package.run(tmp_out)
            code, result = validator.validate_package(out_dir=tmp_out, root=ROOT, write_manifest=False)
            self.assertEqual(code, 0, result)
        guard.assert_unchanged("test_source_artifacts_unchanged")

    def test_live_closure_manifest_read_only_validation(self):
        guard = ProtectedArtifactGuard(
            ROOT,
            ["docs/research_redesign/phase_5/closure/PHASE_5_CLOSURE_PACKAGE_MANIFEST.json"],
        )
        guard.snapshot()
        code, result = validator.validate_package(out_dir=package.OUT, root=ROOT, write_manifest=False)
        guard.assert_unchanged("test_live_closure_manifest_read_only_validation")
        self.assertEqual(code, 0, result)

    def test_manifest_hashes_and_determinism(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            package.run(Path(first))
            package.run(Path(second))
            names = [
                "PHASE_5_CLOSURE_DASHBOARD.md",
                "PHASE_5_MINIMUM_CLOSURE_REQUIREMENTS.md",
                "PM03_C10_PMC6_FINAL_DECISION_BRIEF.md",
                "PHASE_5_CONSOLIDATED_QUARANTINE_DISPOSITION.csv",
                "PHASE_5_RESEARCH_LEAD_ACCEPTANCE_FORM.md",
                "PHASE_5_MASTER_CLOSURE_CHECKLIST.csv",
            ]
            for name in names:
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                    name,
                )
            manifest = json.loads((Path(first) / "PHASE_5_CLOSURE_PACKAGE_MANIFEST.json").read_text(encoding="utf-8"))
            for item in manifest["deliverables"]:
                path = Path(first) / item["path"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])


if __name__ == "__main__":
    unittest.main()
