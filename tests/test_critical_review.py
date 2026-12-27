import csv
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_critical_review as review


class CriticalReviewTests(unittest.TestCase):
    def test_pre_review_copy_and_revised_paper_exist(self):
        self.assertTrue(review.PRE_REVIEW.is_file())
        self.assertTrue(review.PAPER.is_file())
        pre = review.PRE_REVIEW.read_text(encoding="utf-8")
        revised = review.PAPER.read_text(encoding="utf-8")
        self.assertGreater(len(revised), 1000)
        self.assertNotIn("1.1 Research Question and Scope", pre)

    def test_stress_test_population_and_classifications(self):
        with review.STRESS.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 7)
        allowed = {
            "ESTABLISHED_BY_EXISTING_WORK",
            "SUPPORTED_BY_CURRENT_PROJECT",
            "PARTIALLY_SUPPORTED",
            "PROPOSED_BUT_UNTESTED",
            "NOT_ESTABLISHED",
        }
        self.assertTrue(all(row["current_classification"] in allowed for row in rows))

    def test_critical_review_validator(self):
        self.assertEqual(review.main(), 0)

    def test_manifests_and_no_human_decisions(self):
        manifest = json.loads((review.CRITICAL / "CRITICAL_REVIEW_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["provisional_assessment"], "PROMISING_BUT_MAJOR_REVISION_REQUIRED")
        self.assertFalse(manifest["historical_outputs_modified"])


if __name__ == "__main__":
    unittest.main()
