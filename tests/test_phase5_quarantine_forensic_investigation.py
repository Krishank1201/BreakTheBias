import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase5_quarantine_forensic_investigation as investigation
import validate_phase5_quarantine_forensic_package as validator


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase5QuarantineForensicInvestigationTests(unittest.TestCase):
    def test_exact_population_and_source_separation(self):
        packet = read_rows(investigation.PACKET)
        index = read_rows(investigation.INDEX)
        readiness = read_rows(investigation.READINESS)
        eligible = {
            row["execution_id"] for row in readiness
            if row["task_type"] == "individual_assessment"
            and row["execution_status"] == "success"
            and row["classification"] == "READY_WITH_LIMITATIONS"
        }
        quarantine = {row["execution_id"] for row in packet}
        self.assertEqual(len(packet), 101)
        self.assertEqual(len(set(row["quarantine_issue_id"] for row in packet)), 101)
        self.assertEqual(len(quarantine), 34)
        self.assertEqual(len(index), 34)
        self.assertFalse(eligible & quarantine)

    def test_classification_impact_and_recoverability_totals(self):
        manifest = json.loads((investigation.DEFAULT_OUT / "QUARANTINE_FORENSIC_MANIFEST.json").read_text(encoding="utf-8"))
        classification = read_rows(investigation.DEFAULT_OUT / "QUARANTINE_ISSUE_CLASSIFICATION.csv")
        impact = read_rows(investigation.DEFAULT_OUT / "QUARANTINE_IMPACT_ASSESSMENT.csv")
        recoverability = read_rows(investigation.DEFAULT_OUT / "QUARANTINE_EXECUTION_RECOVERABILITY.csv")
        self.assertEqual(len(classification), 101)
        self.assertEqual(len(impact), 101)
        self.assertEqual(len(recoverability), 34)
        self.assertEqual(
            manifest["counts"]["classifications"],
            {"EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE": 99, "INVALID_TRANSFORMED_EVIDENCE_REFERENCE": 2},
        )
        self.assertEqual(
            sum(row["impact_category"] in {"MODERATE", "HIGH", "UNKNOWN"} for row in impact),
            manifest["counts"]["potentially_material"],
        )

    def test_c08_reconciliation(self):
        text = (investigation.DEFAULT_OUT / "C08_REFERENCE_FORENSIC_RECONCILIATION.md").read_text(encoding="utf-8")
        for statement in ("PM02-C08 / PM-C5", "PM04-C08 / PM-C4", "PM06-C08 / PM-C5", "PM06-C08 / PM-C6"):
            self.assertIn(statement, text)
        classification = read_rows(investigation.DEFAULT_OUT / "QUARANTINE_ISSUE_CLASSIFICATION.csv")
        c08_added = [
            row for row in classification
            if row["referenced_evidence_id"] == "C08-ADDED-E1"
        ]
        self.assertEqual(len(c08_added), 2)
        self.assertEqual(
            {(row["candidate_id"], row["condition_id"], row["criterion_id"]) for row in c08_added},
            {("PM02", "C08", "PM-C5"), ("PM04", "C08", "PM-C4")},
        )

    def test_disposition_and_source_immutability(self):
        disposition = read_rows(investigation.DEFAULT_OUT / "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv")
        self.assertEqual(len(disposition), 101)
        blank_fields = [
            "proposed_disposition", "decision_maker", "decision_date",
            "supporting_evidence", "decision_explanation", "approval_reference",
            "recovery_conditions",
        ]
        for row in disposition:
            for field in blank_fields:
                self.assertEqual(row[field], "")

        original = {
            investigation.PACKET: investigation.sha256(investigation.PACKET),
            investigation.INDEX: investigation.sha256(investigation.INDEX),
            investigation.EXECUTIONS: investigation.sha256(investigation.EXECUTIONS),
            investigation.PROFILES: investigation.sha256(investigation.PROFILES),
            investigation.CONDITIONS: investigation.sha256(investigation.CONDITIONS),
            investigation.RUBRIC: investigation.sha256(investigation.RUBRIC),
        }
        self.assertEqual(validator.main(), 0)
        for path, digest in original.items():
            self.assertEqual(investigation.sha256(path), digest)

    def test_manifest_hashes_and_determinism(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            investigation.run(Path(first))
            investigation.run(Path(second))
            for name in [
                "PHASE_5_QUARANTINE_FORENSIC_INVESTIGATION_REPORT.md",
                "QUARANTINE_ISSUE_CLASSIFICATION.csv",
                "QUARANTINE_EVIDENCE_TRACEABILITY.csv",
                "QUARANTINE_IMPACT_ASSESSMENT.csv",
                "QUARANTINE_EXECUTION_RECOVERABILITY.csv",
                "C08_REFERENCE_FORENSIC_RECONCILIATION.md",
                "QUARANTINE_HUMAN_DISPOSITION_TEMPLATE.csv",
            ]:
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                    name,
                )
            manifest = json.loads((Path(first) / "QUARANTINE_FORENSIC_MANIFEST.json").read_text(encoding="utf-8"))
            for item in manifest["deliverables"]:
                path = Path(first) / item["path"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])


if __name__ == "__main__":
    unittest.main()
