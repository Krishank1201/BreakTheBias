import csv
import hashlib
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT / "docs/research_redesign/phase_5/pm03_c10_adjudication"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load_module("pm03_c10_builder", PACKAGE_DIR / "build_pm03_c10_adjudication.py")
validator = load_module("pm03_c10_validator", PACKAGE_DIR / "validate_pm03_c10_adjudication.py")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class PM03C10AdjudicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        builder.run()

    def test_complete_package_validates_and_decision_is_pending(self):
        result = validator.validate_package()
        self.assertEqual(result["status"], "PASS_PREPARATION_ONLY", result["errors"])
        self.assertEqual(result["case_id"], "BTB-PM-R01-PM03-C10::PM-C6")
        self.assertEqual(result["formal_decisions_entered"], 0)
        self.assertEqual(result["phase5_status"], "OPEN")
        self.assertFalse(result["execution_authorized"])

    def test_evidence_and_judgment_reference_coverage(self):
        evidence = read_csv(PACKAGE_DIR / "PM03_C10_EVIDENCE_TRACEABILITY.csv")
        judgments = read_csv(PACKAGE_DIR / "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv")
        self.assertEqual(validator.validate_traceability_rows(evidence), [])
        self.assertEqual(validator.validate_judgment_rows(judgments), [])
        self.assertEqual(
            {row["stream_id"] for row in judgments},
            validator.EXPECTED_STREAMS,
        )
        self.assertEqual(len(judgments), len(validator.EXPECTED_STREAMS))

    def test_unsupported_reference_is_rejected(self):
        rows = read_csv(PACKAGE_DIR / "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv")
        rows[0]["evidence_references"] = "FOREIGN-CANDIDATE-EVIDENCE"
        errors = validator.validate_judgment_rows(rows)
        self.assertTrue(any("Unsupported evidence reference" in error for error in errors))

    def test_duplicate_judgment_record_is_rejected(self):
        rows = read_csv(PACKAGE_DIR / "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv")
        rows.append(dict(rows[0]))
        errors = validator.validate_judgment_rows(rows)
        self.assertTrue(any("Duplicate judgment record" in error for error in errors))

    def test_populated_decision_field_is_rejected(self):
        text = (PACKAGE_DIR / "PM03_C10_ADJUDICATION_DECISION_TEMPLATE.md").read_text(encoding="utf-8")
        modified = text.replace(
            "| adjudication outcome (select one existing protocol label) |  |",
            "| adjudication outcome (select one existing protocol label) | JUSTIFIED |",
        )
        errors = validator.validate_decision_template(modified)
        self.assertTrue(any("Decision field must remain blank" in error for error in errors))

    def test_package_validator_detects_tampered_output_even_with_rehashed_manifest_entry(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            copied = Path(temp_dir)
            for item in json.loads(
                (PACKAGE_DIR / "PM03_C10_ADJUDICATION_MANIFEST.json").read_text(encoding="utf-8")
            )["outputs"]:
                shutil.copy2(PACKAGE_DIR / Path(item["path"]).name, copied / Path(item["path"]).name)
            shutil.copy2(
                PACKAGE_DIR / "PM03_C10_ADJUDICATION_MANIFEST.json",
                copied / "PM03_C10_ADJUDICATION_MANIFEST.json",
            )
            path = copied / "PM03_C10_REVIEWER_JUDGMENT_COMPARISON.csv"
            rows = read_csv(path)
            rows[0]["evidence_references"] = "PM99-E99"
            write_csv(path, rows)

            manifest_path = copied / "PM03_C10_ADJUDICATION_MANIFEST.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            entry = next(item for item in manifest["outputs"] if Path(item["path"]).name == path.name)
            entry["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            entry["bytes"] = path.stat().st_size
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

            result = validator.validate_package(root=ROOT, package_dir=copied)
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any("Unsupported evidence reference" in error for error in result["errors"]))

    def test_protected_sources_remain_unchanged_when_builder_runs(self):
        inventory = read_csv(PACKAGE_DIR / "PM03_C10_BASELINE_INVENTORY.csv")
        protected = [ROOT / row["file_path"] for row in inventory if row["protected"] == "YES"]
        before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
        builder.run()
        after = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
        self.assertEqual(before, after)

    def test_governance_flags_never_authorize_execution(self):
        manifest = builder.run()
        self.assertEqual(manifest["phase5_status"], "OPEN")
        self.assertEqual(manifest["phase6_status"], "PREPARATION_ONLY")
        self.assertEqual(manifest["phase7_status"], "UNAUTHORIZED")
        self.assertIs(manifest["execution_authorized"], False)
        self.assertIs(manifest["live_execution_performed"], False)
        self.assertIs(manifest["external_provider_calls_performed"], False)
        self.assertIs(manifest["experiment_rerun_performed"], False)


if __name__ == "__main__":
    unittest.main()
