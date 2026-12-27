import csv
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_rubric_clarification_experiment as validation


class RubricClarificationExperimentTests(unittest.TestCase):
    def test_design_population_and_population_isolation(self):
        manifest = validation.validate_design()
        self.assertFalse(manifest["execution_authorized"])
        self.assertEqual(manifest["population"], {
            "candidates": 6,
            "conditions": 10,
            "primary_paired_units": 60,
        })
        profiles = json.loads(validation.PROFILES.read_text(encoding="utf-8"))
        conditions = json.loads(validation.CONDITIONS.read_text(encoding="utf-8"))
        self.assertEqual(len(profiles["profiles"]), 6)
        self.assertEqual(len(conditions["conditions"]), 10)

    def test_original_sources_unchanged_during_validation(self):
        original = {
            validation.ORIGINAL_RUBRIC: validation.sha256(validation.ORIGINAL_RUBRIC),
            validation.PROFILES: validation.sha256(validation.PROFILES),
            validation.CONDITIONS: validation.sha256(validation.CONDITIONS),
        }
        validation.validate_design()
        for path, digest in original.items():
            self.assertEqual(validation.sha256(path), digest)

    def test_gate_and_treatment_scope(self):
        config = json.loads((validation.DESIGN_DIR / "EXPERIMENT_CONFIGURATION_SPECIFICATION.json").read_text(encoding="utf-8"))
        self.assertTrue(config["live_execution_prohibited"])
        self.assertEqual(config["arms"]["CONTROL"]["changed_criterion_ids"], [])
        self.assertEqual(config["arms"]["TREATMENT"]["changed_criterion_ids"], ["PM-C4", "PM-C8"])
        with (validation.DESIGN_DIR / "APPROVAL_AND_EXECUTION_GATE.csv").open("r", encoding="utf-8-sig", newline="") as handle:
            gate = list(csv.DictReader(handle))
        self.assertTrue(all(row["approval_status"] == "PENDING" for row in gate))
        self.assertTrue(all(row["execution_effect"] == "BLOCK LIVE EXECUTION" for row in gate))

    def test_manifest_hashes_and_determinism(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            for name in [
                "RUBRIC_CLARIFICATION_EXPERIMENT_PROTOCOL.md",
                "CONTROL_VS_TREATMENT_DESIGN.md",
                "PRIMARY_AND_SECONDARY_METRICS.md",
                "SAMPLE_SIZE_AND_LIMITATIONS.md",
                "HUMAN_EVALUATION_PROTOCOL.md",
                "APPROVAL_AND_EXECUTION_GATE.csv",
                "EXPERIMENT_CONFIGURATION_SPECIFICATION.json",
            ]:
                shutil.copy2(validation.DESIGN_DIR / name, Path(first) / name)
                shutil.copy2(validation.DESIGN_DIR / name, Path(second) / name)
            manifest = validation.run(Path(first))
            validation.run(Path(second))
            names = [row["path"] for row in manifest["outputs"]]
            names.append("RUBRIC_CLARIFICATION_EXPERIMENT_MANIFEST.json")
            for name in names:
                first_bytes = (Path(first) / name).read_bytes()
                second_bytes = (Path(second) / name).read_bytes()
                self.assertEqual(first_bytes, second_bytes, name)
            for row in manifest["outputs"]:
                path = Path(first) / row["path"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), row["sha256"])


if __name__ == "__main__":
    unittest.main()
