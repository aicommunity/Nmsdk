"""Pure unit tests plus an opt-in comparison with the pinned repositories."""
import json
import os
from pathlib import Path
import unittest

import inventory
import features


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.data = {
            "version": 1, "sections": ["Section"],
            "publications": [{"id": "p", "title": "Article", "experiments": {"t": "Table"},
                              "url": "https://doi.org/10.0000/example"}],
            "articles": [{"id": "t", "title": "Topic", "group": 0, "models": ["v"]}],
            "projects": [{"name": "v", "title": "Variant", "number": 1, "topics": ["t"],
                          "path": "one/project.ini", "files": {"input.txt": "example"}}],
        }
        self.files = {"Configs/one/project.ini", "Configs/one/input.txt"}

    def read(self):
        return inventory.catalog("structural", json.dumps(self.data), self.files)

    def test_shared_project_different_experiments(self):
        self.data["projects"].append(dict(self.data["projects"][0], name="w", number=2, topics=[]))
        result = self.read()
        self.assertEqual(["structural:variant:w"], result["variants_without_topic"])
        self.assertEqual(["structural:variant:v"], result["topics"][0]["variants"])

    def test_missing_files_and_case(self):
        for name in sorted(self.files):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Отсутствует"):
                inventory.catalog("structural", json.dumps(self.data), self.files - {name} | {name.upper()})

    def test_duplicate_controls(self):
        for field in ("publications", "articles", "projects"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Повтор"):
                inventory.catalog("structural", json.dumps(dict(self.data, **{field: self.data[field] * 2})), self.files)
        with self.assertRaisesRegex(ValueError, "Повтор"):
            inventory.catalog("structural", '{"topics": [], "topics": []}', self.files)
        self.data["articles"][0]["models"].append("v")
        with self.assertRaisesRegex(ValueError, "Повтор"):
            self.read()

    def test_both_directions(self):
        self.data["projects"][0]["topics"] = []
        with self.assertRaisesRegex(ValueError, "связи"):
            self.read()
        self.data["projects"][0]["topics"] = ["t", "absent"]
        with self.assertRaisesRegex(ValueError, "связи"):
            self.read()
        self.data["publications"][0]["experiments"] = {"absent": "Table"}
        with self.assertRaisesRegex(ValueError, "тема публикации"):
            self.read()

    def test_restricted_source_stops_generation(self):
        for marker in ["time-обучение", "NNeuronTimeLearner", "develop_uni", "не опубликовано",
                       "https://neuromodeler.ru/?x=1&amp;id=34", {"published": False}, "private"]:
            self.data["note"] = marker
            with self.subTest(marker=marker), self.assertRaisesRegex(ValueError, "закрытого"):
                self.read()
        with self.assertRaisesRegex(ValueError, "закрытого"):
            inventory.HelpPage("Help/ru/index.html", "<h1>A</h1><!-- unpublished -->")

    def test_help_fragments(self):
        page, other = "Help/ru/index.html", "Help/ru/other.html"
        texts = {page: '<h1>Home</h1><a href="other.html#method">Read</a>',
                 other: '<h1>Guide</h1><h2><a name="method"></a>Method</h2>'}
        pages = inventory.help_inventory(texts, set(texts))
        self.assertEqual("method", pages[1]["headings"][1]["anchor"])
        for bad in ("other.html#missing", "OTHER.html", "missing.html"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                inventory.help_inventory({**texts, page: f'<h1>Home</h1><a href="{bad}">Read</a>'}, set(texts))
        with self.assertRaisesRegex(ValueError, "Повтор"):
            inventory.HelpPage(other, texts[other] + '<a name="method"></a>')

    def test_web_reference(self):
        self.data["publications"][0]["doi"] = "10.0000/other"
        with self.assertRaisesRegex(ValueError, "DOI"):
            self.read()
        self.data["publications"][0]["url"] = "wrong"
        with self.assertRaisesRegex(ValueError, "ссылка"):
            self.read()

    @unittest.skipUnless(os.getenv("NMSDK_ROOT"), "Set NMSDK_ROOT for the Git snapshot test")
    def test_baseline(self):
        report = inventory.build(Path(os.environ["NMSDK_ROOT"]))
        self.assertFalse(report["publishable"])
        self.assertEqual(report["totals"], dict(help_links=332, help_pages=32, help_sections=309,
                         projects=338, publications=12, topics=32, topics_without_publication=5,
                         variants=340, variants_without_topic=37))
        for key, counts, name in (("neuron", (6, 18, 68), "Fig5"),
                                  ("structural", (6, 14, 272), "Iris2022")):
            lab = report["catalogs"][key]
            self.assertEqual(counts, tuple(len(lab[k]) for k in ("publications", "topics", "variants")))
            ids = {x["id"] for x in lab["variants"]}
            self.assertIn(key + ":variant:" + name, ids)



class FeatureChecks(unittest.TestCase):
    def test_components_are_not_public_by_default(self):
        data = {"schema": 1, "publishable": False, "classes": [
            {"name": "Example", "library": "Sample"},
            {"name": "NNeuronTimeLearner", "library": "Sample"}]}
        counts = features.describe_components(data, {"ClDesc/Sample/ru-RU/Example.xml"})
        self.assertEqual(counts["registered"], 2)
        self.assertEqual(counts["reserved_classes"], 1)
        self.assertEqual(counts["without_description"], 1)
        self.assertEqual([x["review"] for x in data["classes"]], ["pending", "reserved"])

    def test_internal_registry_only(self):
        with self.assertRaisesRegex(ValueError, "internal"):
            features.describe_components({"schema": 1, "publishable": True}, set())

    def test_scopes_and_assets(self):
        row = dict(configuration="x/project.ini", scope="candidate",
                   classes="NNeuronTimeLearnerBranch", readme="0")
        files = {"Configs/x/project.ini"}
        self.assertEqual(features.list_projects([row], files)[0]["review"], "reserved")
        with self.assertRaisesRegex(ValueError, "missing"):
            features.list_projects([row], set())
        with self.assertRaisesRegex(ValueError, "unreviewed"):
            features.list_projects([dict(row, scope="other")], files)
        with self.assertRaises(ValueError):
            features.list_projects([row, row], files)

    def test_options_do_not_include_references_in_descriptions(self):
        raw = ("  -c, --config <path>  Open project\n  --start-calc  See --other\n"
               "  --exit-after-calc  Quit\n  --check-config, --validate-config <path>  Validate")
        self.assertEqual(features.cli_options(raw), [
            "check-config", "config", "exit-after-calc", "start-calc", "validate-config"])
        with self.assertRaisesRegex(ValueError, "incomplete"):
            features.cli_options("--help")

if __name__ == "__main__":
    unittest.main()
