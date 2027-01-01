"""Check private review preparation. All synthetic answers stay in memory."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import independent_review as review
from test_transfer_check import fixture


class TestIndependentReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.material = review.materials()
        cls.files, cls.data, cls.revision = cls.material

    def setUp(self):
        cache = patch.object(review, "materials", return_value=self.material)
        cache.start()
        self.addCleanup(cache.stop)
        private = TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.folder = Path(private.name) / "review"
        review.prepare(self.folder)

    def test_scope_and_sources(self):
        self.assertEqual({k: len(v) for k, v in self.data.items()},
                         {"science": 64, "methods": 113, "course": 10})
        science, methods = self.data["science"], self.data["methods"]
        self.assertEqual(science["source-28"]["edition"]["pages"]["8"]["print"], 306)
        self.assertEqual(science["Fig5"]["exercise"], "28.01")
        self.assertEqual(science["Iris2022"]["exercise"], "30.01")
        self.assertEqual(set(science["30.05"]["recognition"]["projects"]),
                         {"Stage05", "Stage06", "Lag05", "Lag06"})
        self.assertEqual(len(science["30.05"]["archive"]["authorRecords"]), 14)
        self.assertEqual(methods["30.05"]["comparison"]["input"], 5)
        self.assertNotIn("recognition", methods["30.05"])
        self.assertEqual(sum("testInput" in e for e in methods.values()), 18)
        self.assertEqual(sum(len(e["exercise"]["fields"]) for e in methods.values() if "testInput" in e), 53)
        self.assertEqual(sum("action" in e and e["action"] is None for e in methods.values()), 6)
        for key in ("05.04", "08.04", "15.02", "28.01", "30.01"):
            self.assertIn("exercise", methods[key])
            self.assertNotIn("exercise", science[key])

    def test_separation_and_no_credit(self):
        summary = review.inspect(self.folder)
        self.assertEqual(summary["buildCount"], 0)
        self.assertEqual(summary["reports"]["science"], {"pending": 64})
        self.assertEqual(summary["reports"]["methods"], {"pending": 113})
        for sheet in review.SHEETS:
            files = list((self.folder / "handouts" / sheet).iterdir())
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].read_bytes(), review.assets.lf(
                (review.TRANSFER / f"Participant-{sheet}.ru.md").read_bytes()))
            self.assertEqual(summary["reports"]["course-" + sheet], {"pending": 10})
            self.assertEqual(summary["reports"]["transfer-" + sheet]["observations"], 0)
        self.assertNotIn("accepted", json.dumps(summary))

    def test_protect_existing_folder_and_sources(self):
        with self.assertRaises(FileExistsError):
            review.prepare(self.folder)
        with self.assertRaises(ValueError):
            review.prepare(review.ROOT / "Docs" / "PrivateReview")

    def test_changed_materials(self):
        (self.folder / "science/Materials.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "different material"):
            review.inspect(self.folder)

    def test_incomplete_or_foreign_form(self):
        form = review.template("science", self.data["science"], self.revision)
        row = form["items"]["02.01"]
        for change in (dict(revision="old"), dict(role="methods"), dict(items={}), dict(approved=True),
                       dict(items=dict(form["items"], **{"02.01": dict(row, result="supported")}))):
            with self.assertRaises(ValueError):
                review.coverage(dict(form, **change), "science", self.data["science"], self.revision)
        form.update(reviewer="R01", build="test")
        for result in ("supported", "revise", "unavailable"):
            row.update(result=result, source="fixture", observation="fixture", limits=" ")
            with self.assertRaises(ValueError):
                review.coverage(form, "science", self.data["science"], self.revision)

    def pretend(self, changes):
        original = review.load

        def copy_form(path):
            form = original(path)
            fn = changes.get(path.relative_to(self.folder).as_posix())
            if fn:
                return fn(deepcopy(form))
            return form

        with patch.object(review, "load", side_effect=copy_form):
            return review.inspect(self.folder)

    def test_reviewers_and_adverse_results(self):
        def answer(form):
            form.update(reviewer="R02", build="synthetic")
            row = form["items"]["02.01"]
            row.update(dict.fromkeys(row, "private comment"), result="revise")
            return form

        summary = self.pretend({"methods/Review.json": answer})
        self.assertEqual(summary["reports"]["methods"], {"revise": 1, "pending": 112})
        self.assertNotIn("private comment", json.dumps(summary))
        with self.assertRaisesRegex(ValueError, "specialist"):
            self.pretend({"methods/Review.json": answer, "science/Review.json": answer})

    def test_consent_and_sheet_binding(self):
        def session(form):
            return dict(form, reviewer="R01", build="synthetic", participant="P01", consent=True)

        study = "observer/F/Course.json"
        with self.assertRaisesRegex(ValueError, "consent"):
            self.pretend({study: lambda f: dict(session(f), consent=False)})
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.pretend({study: session, "observer/F/Record.json": lambda _: fixture("F")})
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.pretend({"observer/G/Record.json": lambda _: fixture("F")})
        with self.assertRaisesRegex(ValueError, "repeated"):
            self.pretend({"observer/F/Record.json": lambda _: fixture("F"),
                          "observer/G/Record.json": lambda _: fixture("G")})

    def test_one_observation_does_not_cover_course(self):
        report = self.pretend({"observer/G/Record.json": lambda _: fixture("G")})["reports"]
        self.assertEqual(report["transfer-G"]["transfer"], "undetermined")
        self.assertEqual(report["course-G"], {"pending": 10})
        self.assertEqual(report["transfer-F"]["form"], "pending")


if __name__ == "__main__":
    unittest.main()
