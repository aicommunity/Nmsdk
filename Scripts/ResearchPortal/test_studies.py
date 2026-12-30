"""Controls for the study register. All mutations stay in memory."""
import copy
import json
from pathlib import Path
import unittest

from studies import sources, validate

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / "Docs/ResearchPortal/Studies.json"


class StudyRegister(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(REGISTER.read_bytes())
        self.row = self.data["studies"][0]

    @unittest.skipUnless((ROOT / ".git").exists() and (ROOT / "Bin/.git").exists(), "Git history required")
    def test_baseline(self):
        totals = validate(ROOT, self.data)
        self.assertEqual(totals["studies"], 34)
        self.assertEqual(totals["sources"], 84)
        self.assertEqual(totals["topics_without_publication"], 5)
        self.assertEqual(totals["with_article_context"], 6)

    def test_release_and_reserve(self):
        for key, value in (("publishable", True), ("reserved", {"title": "extra"})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(ROOT, dict(self.data, **{key: value}))

    def test_duplicate_question(self):
        other = copy.deepcopy(self.row)
        other["id"] = "study:99"
        self.data["studies"].append(other)
        with self.assertRaisesRegex(ValueError, "вопросах"):
            validate(ROOT, self.data)

    def test_unlinked_topic(self):
        for row in self.data["studies"]:
            row["catalog_topic"] = None
        with self.assertRaisesRegex(ValueError, "темами"):
            validate(ROOT, self.data)

    def test_unknown_article(self):
        self.row["article_context"] = "neuron:publication:missing"
        with self.assertRaisesRegex(ValueError, "контекст"):
            validate(ROOT, self.data)

    @unittest.skipUnless((ROOT / ".git").exists(), "Git history required")
    def test_missing_blob(self):
        with self.assertRaisesRegex(ValueError, "Нет файла"):
            sources(ROOT, {"Docs/Audit/no-such-observations.csv"})

    def test_report_without_data(self):
        self.row["data"] = []
        with self.assertRaisesRegex(ValueError, "методика и данные"):
            validate(ROOT, self.data)

    def test_outside_tree(self):
        self.row["data"] = ["Reports/../outside.csv"]
        with self.assertRaisesRegex(ValueError, "Недопустимый путь"):
            validate(ROOT, self.data)

    def test_interpretation_limit(self):
        self.row["limit"] = ""
        with self.assertRaisesRegex(ValueError, "Неполная карточка"):
            validate(ROOT, self.data)


if __name__ == "__main__":
    unittest.main()
