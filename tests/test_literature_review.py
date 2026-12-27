import csv
import re
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_literature_review as literature


class LiteratureReviewTests(unittest.TestCase):
    def test_bibliography_population_and_uniqueness(self):
        with literature.BIBLIOGRAPHY.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 22)
        self.assertEqual([row["bib_id"] for row in rows], [f"[{n}]" for n in range(1, 23)])
        self.assertEqual(len({row["full_title"].lower() for row in rows}), 22)

    def test_primary_urls_and_verification_status(self):
        with literature.BIBLIOGRAPHY.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        for row in rows:
            self.assertTrue(row["doi_or_official_url"].startswith("https://"))
            self.assertEqual(row["primary_source_inspected"].upper(), "YES")
            self.assertNotEqual(row["authors"], "")
            self.assertNotEqual(row["year"], "")

    def test_paper_citation_numbers(self):
        paper = literature.PAPER.read_text(encoding="utf-8")
        citations = {int(value) for value in re.findall(r"\[(\d+)\]", paper)}
        self.assertTrue(all(1 <= value <= 22 for value in citations))

    def test_literature_validator(self):
        self.assertEqual(literature.main(), 0)


if __name__ == "__main__":
    unittest.main()
