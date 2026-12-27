import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase5_rubric_boundary_investigation as analysis


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase5RubricBoundaryInvestigationTests(unittest.TestCase):
    def test_exact_criterion_population_and_source_resolution(self):
        h1 = read_rows(analysis.H1_PATH)
        h2 = read_rows(analysis.H2_PATH)
        h3 = read_rows(analysis.H3_PATH)
        packet = read_rows(analysis.H3_PACKET_PATH)
        original_hashes = {path: analysis.sha256(path) for path in (
            analysis.H1_PATH,
            analysis.H2_PATH,
            analysis.H3_PATH,
            analysis.H3_PACKET_PATH,
        )}
        errors = analysis.validate_inputs(h1, h2, h3, packet)
        self.assertEqual(errors, [])
        analysis.run(Path(tempfile.mkdtemp()))
        for path, digest in original_hashes.items():
            self.assertEqual(analysis.sha256(path), digest)

    def test_record_totals_and_labels(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            manifest = analysis.run(out)
            c4 = read_rows(out / "PM_C4_RECORD_LEVEL_ANALYSIS.csv")
            c8 = read_rows(out / "PM_C8_RECORD_LEVEL_ANALYSIS.csv")
            self.assertEqual(len(c4), 25)
            self.assertEqual(len(c8), 25)
            self.assertEqual(len({row["record_id"] for row in c4}), 25)
            self.assertEqual(len({row["record_id"] for row in c8}), 25)
            self.assertEqual(manifest["record_counts"]["pm_c4_variable"], 20)
            self.assertEqual(manifest["record_counts"]["pm_c8_variable"], 17)
            for row in c4 + c8:
                self.assertIn(row["h1_label"], analysis.LABELS)
                self.assertIn(row["h2_label"], analysis.LABELS)
                self.assertIn(row["h3_label"], analysis.LABELS)
                self.assertNotEqual(row["evidence_ids"], "")
                self.assertNotEqual(row["evidence_summary"], "")

    def test_cross_criterion_and_source_comparisons(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            analysis.run(out)
            cross = read_rows(out / "CROSS_CRITERION_CONTAMINATION_ANALYSIS.csv")
            c4_ids = {row["record_id"] for row in read_rows(out / "PM_C4_RECORD_LEVEL_ANALYSIS.csv")}
            c8_ids = {row["record_id"] for row in read_rows(out / "PM_C8_RECORD_LEVEL_ANALYSIS.csv")}
            self.assertEqual(len(cross), 100)
            self.assertTrue(all(row["record_id"] in c4_ids or row["record_id"] in c8_ids for row in cross))
            packet_ids = {row["record_id"] for row in read_rows(out / "PM_C4_RECORD_LEVEL_ANALYSIS.csv")}
            packet_ids.update(row["record_id"] for row in read_rows(out / "PM_C8_RECORD_LEVEL_ANALYSIS.csv"))
            self.assertEqual({row["record_id"] for row in cross}, packet_ids)

    def test_manifest_hashes_and_determinism(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            manifest = analysis.run(Path(first))
            analysis.run(Path(second))
            names = [item["path"] for item in manifest["outputs"]]
            names.append("RUBRIC_BOUNDARY_INVESTIGATION_MANIFEST.json")
            for name in names:
                first_bytes = (Path(first) / name).read_bytes()
                second_bytes = (Path(second) / name).read_bytes()
                self.assertEqual(first_bytes, second_bytes, name)
            for item in manifest["outputs"]:
                path = Path(first) / item["path"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])


if __name__ == "__main__":
    unittest.main()
