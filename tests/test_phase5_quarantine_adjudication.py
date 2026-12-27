import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_phase5_quarantine_adjudication as preparation
import validate_phase5_quarantine_adjudication as validator


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase5QuarantineAdjudicationTests(unittest.TestCase):
    def test_exact_issue_and_execution_coverage(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            preparation.run(out)
            issues = read_rows(out / "QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv")
            executions = read_rows(out / "QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv")
            self.assertEqual(len(issues), 101)
            self.assertEqual(len(set(row["issue_id"] for row in issues)), 101)
            self.assertEqual(len(executions), 34)
            self.assertEqual(len(set(row["execution_id"] for row in executions)), 34)

    def test_all_decision_fields_blank_and_eligibility_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            preparation.run(out)
            issues = read_rows(out / "QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv")
            executions = read_rows(out / "QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv")
            issue_fields = [
                "disposition", "evidence_examined", "human_rationale",
                "changes_analytical_eligibility", "methodological_limitation",
                "adjudicator_id", "decision_timestamp_utc", "independence_attestation",
                "approval_reference",
            ]
            execution_fields = [
                "execution_disposition", "execution_human_rationale",
                "changes_analytical_eligibility", "adjudicator_id",
                "decision_timestamp_utc", "independence_attestation",
                "approval_reference", "methodological_limitation",
            ]
            for row in issues:
                for field in issue_fields:
                    self.assertEqual(row[field], "")
            for row in executions:
                for field in execution_fields:
                    self.assertEqual(row[field], "")

    def test_invalid_and_completed_disposition_validation(self):
        issue_row = {
            "issue_id": "QI-001",
            "execution_id": "BTB-PM-R01-PM01-C02",
            "disposition": "NOT_A_VALID_DISPOSITION",
            "human_rationale": "test",
            "changes_analytical_eligibility": "YES",
            "adjudicator_id": "TEST",
            "decision_timestamp_utc": "2026-12-27T00:00:00Z",
        }
        errors = validator.validate_disposition_row(issue_row)
        self.assertGreater(len(errors), 0)

        completed = dict(issue_row)
        completed["disposition"] = "CONFIRM_QUARANTINE"
        completed["changes_analytical_eligibility"] = "NO"
        self.assertEqual(validator.validate_disposition_row(completed), [])

    def test_validator_and_manifest_determinism(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            manifest = preparation.run(Path(first))
            preparation.run(Path(second))
            names = [
                "QUARANTINE_ADJUDICATION_PROTOCOL.md",
                "QUARANTINE_ADJUDICATOR_INSTRUCTIONS.md",
                "QUARANTINE_ISSUE_REVIEW_TEMPLATE.csv",
                "QUARANTINE_EXECUTION_LEVEL_SUMMARY.csv",
                "QUARANTINE_ADJUDICATION_DECISION_GUIDE.md",
                "QUARANTINE_ADJUDICATION_READINESS_REPORT.md",
            ]
            for name in names:
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                    name,
                )
            self.assertEqual(manifest["counts"]["issue_rows"], 101)
            self.assertEqual(manifest["counts"]["execution_rows"], 34)


if __name__ == "__main__":
    unittest.main()
