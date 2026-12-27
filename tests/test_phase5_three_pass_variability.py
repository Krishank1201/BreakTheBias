import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase5_three_pass_variability as analysis


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class Phase5ThreePassVariabilityTests(unittest.TestCase):
    def test_inputs_have_exact_coverage_and_source_is_preserved(self):
        source_hash = analysis.sha256(analysis.H3_PATH)
        h1, h2, h3, packet = (analysis.read_csv(path) for path in (analysis.H1_PATH, analysis.H2_PATH, analysis.H3_PATH, analysis.H3_PACKET_PATH))
        _, errors = analysis.validate_passes(h1, h2, h3, packet)
        errors.extend(analysis.validate_evidence_references(h3, packet))
        self.assertEqual(errors, [])
        self.assertEqual(analysis.sha256(analysis.H3_PATH), source_hash)

    def test_transition_and_group_totals_reconcile(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            analysis.run(out)
            transitions = rows(out / "THREE_PASS_TRANSITION_SUMMARY.csv")
            for pair in ("H1-H2", "H1-H3", "H2-H3"):
                self.assertEqual(sum(int(r["count"]) for r in transitions if r["pair"] == pair), 200)
            for file_name, dimension, expected in (
                ("CRITERION_VARIABILITY_ANALYSIS.csv", "criterion", analysis.CRITERIA),
                ("CONDITION_VARIABILITY_ANALYSIS.csv", "condition", analysis.CONDITIONS),
                ("CANDIDATE_VARIABILITY_ANALYSIS.csv", "candidate", analysis.CANDIDATES),
            ):
                grouped = rows(out / file_name)
                self.assertEqual(tuple(r[dimension] for r in grouped), expected)
                self.assertEqual(sum(int(r["record_count"]) for r in grouped), 200)
                for r in grouped:
                    n = int(r["record_count"])
                    self.assertEqual(int(r["h1_h3_agree"]) + int(r["h1_h3_disagree"]), n)
                    pct = 0 if n == 0 else 100 * int(r["h1_h3_agree"]) / n
                    self.assertEqual(float(r["h1_h3_agreement_pct"]), round(pct, 2))

    def test_record_classifications_patterns_and_manifest_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            manifest = analysis.run(out)
            record_rows = rows(out / "THREE_PASS_RECORD_LEVEL_ANALYSIS.csv")
            self.assertEqual(len(record_rows), 200)
            for r in record_rows:
                expected = analysis.variability_classification(r["h1_judgment"], r["h2_judgment"], r["h3_judgment"])
                self.assertEqual(r["variability_classification"], expected)
                self.assertIn(r["h1_judgment"], analysis.LABELS)
                self.assertIn(r["h2_judgment"], analysis.LABELS)
                self.assertIn(r["h3_judgment"], analysis.LABELS)
            pattern_rows = rows(out / "EVIDENCE_PATTERN_REGISTER.csv")
            self.assertTrue({r["review_case_id"] for r in pattern_rows}.issubset({r["review_case_id"] for r in record_rows}))
            self.assertEqual(len(pattern_rows), manifest["record_counts"]["changed_at_least_once"])
            for item in manifest["outputs"]:
                path = out / item["path"]
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item["sha256"])

    def test_outputs_are_deterministic(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            analysis.run(Path(first))
            analysis.run(Path(second))
            names = sorted(p.name for p in Path(first).iterdir())
            self.assertEqual(names, sorted(p.name for p in Path(second).iterdir()))
            for name in names:
                self.assertEqual((Path(first) / name).read_bytes(), (Path(second) / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
