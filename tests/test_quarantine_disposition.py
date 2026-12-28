import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "docs/research_redesign/phase_5/quarantine_adjudication/disposition_package"


def load_module(name: str, path: Path):
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load_module("quarantine_disposition_builder", PACKAGE / "build_quarantine_disposition.py")
validator = load_module("quarantine_disposition_validator", PACKAGE / "validate_quarantine_disposition.py")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class QuarantineDispositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        builder.run()
        cls.sources = builder.load_sources()
        cls.register_path = PACKAGE / "QUARANTINE_DISPOSITION_MASTER_REGISTER.csv"
        cls.execution_path = PACKAGE / "QUARANTINE_34_EXECUTION_DISPOSITION_SUMMARY.csv"
        cls.register = read_csv(cls.register_path)

    def fresh_rows(self):
        return [dict(row) for row in self.register]

    def test_complete_package_validates_with_governance_pending(self):
        result = validator.validate_package()
        self.assertEqual(result["status"], "PASS_PREPARATION_ONLY", result["errors"])
        self.assertEqual(result["issue_rows"], 101)
        self.assertEqual(result["unique_issue_ids"], 101)
        self.assertEqual(result["execution_rows"], 34)
        self.assertEqual(result["unique_execution_ids"], 34)
        self.assertEqual(result["human_decisions_completed"], 0)
        self.assertEqual(result["human_decisions_pending"], 101)
        self.assertEqual(result["phase5_status"], "OPEN")
        self.assertFalse(result["execution_authorized"])

    def test_builder_reproduces_package_hashes(self):
        manifest_path = PACKAGE / "QUARANTINE_DISPOSITION_MANIFEST.json"
        before_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        paths = [PACKAGE / item["path"] for item in before_manifest["outputs"]]
        paths.append(manifest_path)
        before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
        builder.run()
        after = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
        self.assertEqual(after, before)

    def test_historical_issue_impact_and_execution_recoverability_counts(self):
        manifest = json.loads((PACKAGE / "QUARANTINE_DISPOSITION_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["counts"]["issue_classifications"], {
            "EVIDENCE_PRESENT_BUT_NOT_ELIGIBLE": 99,
            "INVALID_TRANSFORMED_EVIDENCE_REFERENCE": 2,
        })
        self.assertEqual(manifest["counts"]["impact_categories"], {
            "HIGH": 11,
            "LOW": 69,
            "MODERATE": 21,
        })
        self.assertEqual(manifest["counts"]["recoverability_executions"], {
            "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS": 18,
            "REQUIRES_HUMAN_REVIEW": 16,
        })
        self.assertEqual(manifest["counts"]["unknown_evidence_ids"], 0)
        self.assertEqual(manifest["counts"]["wrong_candidate_references"], 0)

    def test_duplicate_issue_id_is_rejected(self):
        rows = self.fresh_rows()
        rows.append(dict(rows[0]))
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("Duplicate issue IDs" in error for error in errors))

    def test_missing_issue_id_is_rejected(self):
        rows = self.fresh_rows()
        rows.pop()
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("exactly 101 rows" in error for error in errors))
        self.assertTrue(any("issue IDs differ" in error for error in errors))

    def test_invalid_execution_mapping_is_rejected(self):
        rows = self.fresh_rows()
        rows[0]["execution_id"] = "BTB-PM-R01-PM99-C99"
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("Source mapping mismatch (execution_id)" in error for error in errors))

    def test_wrong_candidate_attribution_is_rejected(self):
        rows = self.fresh_rows()
        rows[0]["candidate_id"] = "PM99"
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("Source mapping mismatch (candidate_id)" in error for error in errors))

    def test_wrong_criterion_mapping_is_rejected(self):
        rows = self.fresh_rows()
        rows[0]["criterion_id"] = "PM-C8"
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("Source mapping mismatch (criterion_id)" in error for error in errors))

    def test_fabricated_evidence_reference_is_rejected(self):
        rows = self.fresh_rows()
        rows[0]["referenced_evidence_id"] = "PM99-E99"
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("Source mapping mismatch (referenced_evidence_id)" in error for error in errors))

    def test_human_disposition_cannot_be_prefilled(self):
        rows = self.fresh_rows()
        rows[0]["disposition"] = "CONFIRM_QUARANTINE"
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("Human decision field is populated (disposition)" in error for error in errors))

    def test_unsupported_impact_severity_is_rejected(self):
        rows = self.fresh_rows()
        rows[0]["impact_category"] = "CRITICAL"
        errors = validator.validate_register_rows(rows, self.sources)
        self.assertTrue(any("source-derived field mismatch (impact_category)" in error for error in errors))

    def test_changed_protected_source_is_rejected(self):
        manifest = json.loads((PACKAGE / "QUARANTINE_DISPOSITION_MANIFEST.json").read_text(encoding="utf-8"))
        source = next(item for item in manifest["source_artifacts"] if item["path"].endswith("executions.jsonl"))
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            changed_path = temp_root / source["path"]
            changed_path.parent.mkdir(parents=True)
            shutil.copy2(ROOT / source["path"], changed_path)
            changed_path.write_bytes(changed_path.read_bytes() + b"\n")
            errors = validator.validate_source_artifacts(temp_root, [source])
        self.assertTrue(any("source artifact changed" in error for error in errors))

    def test_execution_summary_linkage_and_human_fields(self):
        rows = read_csv(self.execution_path)
        self.assertEqual(len(rows), 34)
        self.assertEqual(len({row["execution_id"] for row in rows}), 34)
        errors = validator.validate_execution_rows(rows, self.register, self.sources)
        self.assertEqual(errors, [])
        rows[0]["issue_ids"] = "QI-999"
        errors = validator.validate_execution_rows(rows, self.register, self.sources)
        self.assertTrue(any("Issue-to-execution linkage mismatch" in error for error in errors))
        rows = read_csv(self.execution_path)
        rows[0]["recoverability_outcome"] = "RECONSTRUCTION_POSSIBLE_WITH_LIMITATIONS"
        errors = validator.validate_execution_rows(rows, self.register, self.sources)
        self.assertTrue(any("Recoverability label mismatch" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
