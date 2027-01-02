"""Controls for the 2022 Iris profile and the stored, deliberately distinct evidence sources."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import iris_protocol as iris


class IrisProtocol(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        root = Path(private.name)
        self.profile = shutil.copytree(iris.PROFILE, root / "Iris2022")
        self.catalog, self.archive, self.control = (root / f"{n}.json" for n in ("catalog", "archive", "control"))
        for source, target in zip((iris.CATALOG, iris.ARCHIVE, iris.CONTROL), (self.catalog, self.archive, self.control)):
            shutil.copyfile(source, target)

    def verify(self):
        return iris.verify(self.profile, self.catalog, self.archive, self.control)

    def change(self, file, mutate):
        obj = json.loads(file.read_bytes())
        mutate(obj)
        file.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False), encoding="utf-8")

    @staticmethod
    def entry(catalog):
        return next(r for r in catalog["projects"] if r["name"] == "Iris2022")

    def test_reference_observations(self):
        report = self.verify()
        self.assertEqual(json.loads(json.dumps(report)), report)
        self.assertEqual((report["decisions"], report["structures"]), (2100, 140))
        stages = report["stages"]
        self.assertEqual([s["errors"] for s in stages], [28, 20, 13, 12, 12, 8, 10, 18, 26, 37, 43, 49, 50, 43])
        self.assertEqual([s["stage"] for s in stages if s["response51"] and s["response61"]], [6, 7, 8])
        self.assertEqual((report["first61"], report["lost51"]), (6, 9))
        self.assertEqual(stages[5]["D"], [11, 16, 13, 14, 1])
        self.assertEqual(stages[5]["S"], [21, 27, 24, 25, 1])
        self.assertEqual([(s["fp"], s["fn"]) for s in stages[3:5]], [(3, 9), (2, 10)])
        self.assertEqual(report["equalTotals"], dict(stages=[4, 5], errors=12, changed=[54, 57, 73, 78, 94, 134]))
        for name in iris.FILES:
            path = self.profile / name
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        self.assertEqual(report, self.verify())

    def test_mode_in_both_xml_sources(self):
        for filename in ("Model_00.xml", "Parameters_00.xml"):
            path = self.profile / filename
            content = path.read_bytes()
            path.write_bytes(content.replace(b">2</HistoricalCompatibility>", b">1</HistoricalCompatibility>"))
            with self.subTest(filename=filename), self.assertRaisesRegex(ValueError, filename+".*HistoricalCompatibility"):
                self.verify()
            path.write_bytes(content)

    def test_primary_and_additional_patterns_cannot_be_exchanged(self):
        path = self.profile / "Parameters_00.xml"
        path.write_text(path.read_text().replace("AdditionalInputPattern", "swap")
                        .replace("InputPattern", "AdditionalInputPattern").replace("swap", "InputPattern"))
        with self.assertRaisesRegex(ValueError, "InputPattern.*51"):
            self.verify()

    def test_input_order_and_truncation(self):
        path = self.profile / "input_data.txt"
        lines = path.read_bytes().splitlines()
        path.write_bytes(b"\n".join(lines[:-1]))
        with self.assertRaisesRegex(ValueError, "150 rows"):
            self.verify()
        lines[50], lines[60] = lines[60], lines[50]
        path.write_bytes(b"\n".join(lines))
        with self.assertRaisesRegex(ValueError, "row 51"):
            self.verify()

    def test_strict_profile_and_catalog_hashes(self):
        path = self.profile / "README.md"
        path.write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "README"):
            self.verify()
        self.change(self.catalog, lambda c: self.entry(c)["files"].update({"README.md": iris.digest(b"other")}))
        with self.assertRaisesRegex(ValueError, "profile digest"):
            self.verify()
        (self.profile / "extra.ini").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "six files"):
            self.verify()

    def test_catalog_mode_and_published_totals(self):
        self.change(self.catalog, lambda c: self.entry(c).update(compatibility=1))
        with self.assertRaisesRegex(ValueError, "compatibility"):
            self.verify()
        shutil.copyfile(iris.CATALOG, self.catalog)
        self.change(self.catalog, lambda c: self.entry(c)["references"][0]["values"][0]["value"].pop())
        with self.assertRaisesRegex(ValueError, "published totals"):
            self.verify()

    def test_the_mean_profile_is_a_different_experiment(self):
        shutil.copyfile(iris.CONTROL.with_name("IrisMean2022.json"), self.control)
        other, = json.loads(self.control.read_bytes())["stages"]
        self.assertEqual((other["fp"], other["fn"]), (19, 1))
        with self.assertRaisesRegex(ValueError, "profile"):
            self.verify()

    def test_same_total_does_not_hide_reversed_roles_or_a_swapped_stage(self):
        self.change(self.control, lambda c: c["stages"][3].update(fp=2, fn=10))
        with self.assertRaisesRegex(ValueError, "control stage 4.*fp"):
            self.verify()
        shutil.copyfile(iris.CONTROL, self.control)
        self.change(self.archive, lambda a: a["authorRecords"][3].update(a["authorRecords"][4]))
        with self.assertRaisesRegex(ValueError, "stage 4"):
            self.verify()

    def test_two_coordinates_with_same_class_and_opposite_answers(self):
        def swap(stages, k=14, left=62, right=96):
            bits = list(stages[k-1]["bits"])
            self.assertNotEqual(bits[left-1], bits[right-1])
            bits[left-1], bits[right-1] = bits[right-1], bits[left-1]
            stages[k-1]["bits"] = "".join(bits)

        self.change(self.control, lambda c: swap(c["stages"]))
        with self.assertRaisesRegex(ValueError, "control stage 14.*position 62"):
            self.verify()
        # Matching total, fp/fn, both training responses and all three local
        # copies still cannot substitute for the independent author signature.
        self.change(self.catalog, lambda c: swap(self.entry(c)["recorded"]))
        self.change(self.archive, lambda a: swap(a["authorRecords"]))
        with self.assertRaisesRegex(ValueError, "Iris.canonical"):
            self.verify()

    def test_incomplete_or_ill_typed_records(self):
        for mutate, reason in (
            (lambda a: a["authorRecords"].pop(), "14 stages"),
            (lambda a: a["authorRecords"][5].update(bits="0"*149), "150 decisions"),
            (lambda a: a["authorRecords"][7]["D"].pop(), "five positive"),
            (lambda a: a["authorRecords"][1].update(S=[True]*5), "five positive"),
            (lambda a: a.update(version=True), "version"),
            (lambda a: a.update(initial=61, additional=51), "initial"),
            (lambda a: a["publishedErrors"].reverse(), "table 1")):
            shutil.copyfile(iris.ARCHIVE, self.archive)
            self.change(self.archive, mutate)
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.verify()

    def test_duplicate_fields_and_wrong_control_source(self):
        self.archive.write_bytes(b'{"initial":51,' + self.archive.read_bytes().lstrip()[1:])
        with self.assertRaisesRegex(ValueError, "duplicate key initial"):
            self.verify()
        shutil.copyfile(iris.ARCHIVE, self.archive)
        self.change(self.control, lambda c: c.update(inputSHA256="0"*64))
        with self.assertRaisesRegex(ValueError, "inputSHA256"):
            self.verify()

    def test_diagnostic_training_history_is_not_an_author_stage(self):
        self.change(self.control, lambda c: c["training"].pop())
        with self.assertRaisesRegex(ValueError, "92 training"):
            self.verify()
        shutil.copyfile(iris.CONTROL, self.control)
        self.change(self.control, lambda c: c["training"][27].update(time=118.637))
        with self.assertRaisesRegex(ValueError, "step 28.*time"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
