"""Separate a numbered bibliography entry from a website article with the same number."""
import unittest
from bibliography import match


class BibliographyTest(unittest.TestCase):
    def setUp(self):
        self.rows = {
            "44": {"introtext": (
                '<ol><li id="ref34"><div>Title B. <a href="https://doi.org/10.1234/EXAMPLE">DOI</a></div>'
                '<details><ul><li><a href="/index.php?id=72">Step 1</a></li>'
                '<li><a href="/index.php?id=73">Step 2</a></li></ul></details></li>'
                '<li id="ref35">Other work</li></ol>')},
            "72": {"title": "data"}, "73": {"title": "figures"}}
        self.pub = {"id": "p1", "doi": "10.1234/example", "title": "Title B"}
        self.inventory = {"catalogs": {"lab": {"publications": [self.pub]}}}

    def test_nested_links(self):
        result = match(self.rows, self.inventory)
        self.assertEqual(result["records"][0]["matched_by"], "doi")
        self.assertEqual(result["records"][0]["related_articles"], [72, 73])
        self.assertIsNone(result["records"][1]["catalog"])
        self.assertFalse(result["publishable"])

    def test_title_only(self):
        self.pub["doi"] = None
        self.pub["title"] = "Other work"
        result = match(self.rows, self.inventory)
        self.assertEqual(result["records"][1]["matched_by"], "title")

    def test_conflicting_doi(self):
        self.pub["doi"] = "10.1234/wrong"
        with self.assertRaisesRegex(ValueError, "conflict"):
            match(self.rows, self.inventory)

    def test_closed_page(self):
        self.rows["44"]["introtext"] = self.rows["44"]["introtext"].replace("?id=72", "?id=34")
        with self.assertRaisesRegex(ValueError, "unavailable"):
            match(self.rows, self.inventory)

    def test_missing_page(self):
        del self.rows["73"]
        with self.assertRaisesRegex(ValueError, "missing"):
            match(self.rows, self.inventory)

    def test_duplicate_reference(self):
        self.rows["44"]["introtext"] = self.rows["44"]["introtext"].replace("ref35", "ref34")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            match(self.rows, self.inventory)


if __name__ == "__main__":
    unittest.main()
