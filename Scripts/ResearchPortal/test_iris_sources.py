"""Синтетические проверки без PDF-библиотеки, сайта и материалов автора."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
import warnings
from zipfile import ZipFile

import iris_sources as sources


PAGE = """Table 1. The number of incorrect answers when recognizing the entire dataset.
Learning iteration instance 61 Arithmetic mean of
instances 1 2 3 4 5 6 7 8 9 10 11 12 13 14
3 3 3 3 3 3 3 3 3 3 3 3 3 3 20"""


class IrisSources(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.folder = Path(private.name)
        # Two false positives and one miss. Move the miss each stage.
        self.rows, self.review = [], []
        canonical = ""
        for i in range(14):
            bits = "1" + "0"*49 + "1"*i + "0" + "1"*(49-i) + "0"*49 + "1"
            self.rows.append(dict(D=[i+1, 2, 3, 4, 1], S=[9, 8, 7, 6, 1], bits=bits))
            self.review.append(dict(graph=[i+1, 2, 3, 4, 1, 9, 8, 7, 6, 1], bits=bits, fp=2, fn=1))
            canonical += f"{i+1},2,3,4,1|9,8,7,6,1|{bits}\n"
        self.protocol = dict(stages=[dict(r, fp=2, fn=1) for r in deepcopy(self.rows)],
                             publishedErrors=[3]*14, recordsSha256=sha256(canonical.encode()).hexdigest())

    def compare(self, text=PAGE):
        path = self.folder / "review.json"
        path.write_text(json.dumps(self.review), encoding="utf-8")
        return sources.compare(self.rows, sources.decode(path.read_bytes()), sources.table(text)[0], self.protocol)

    def bundle(self, *, origin=sources.ORIGIN, digest=None, copies=1, saved=b'{"version":1}'):
        path = self.folder / "site.zip"
        data = json.dumps(self.rows).encode()
        manifest = {
            sources.AUTHOR: [origin, digest or sha256(data).hexdigest()],
            sources.CONTROL: ["Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json",
                              sha256(saved).hexdigest()],
        }
        with ZipFile(path, "w") as archive, warnings.catch_warnings():
            warnings.filterwarnings("ignore", "Duplicate name")
            for _ in range(copies):
                archive.writestr(sources.AUTHOR, data)
            archive.writestr(sources.CONTROL, saved)
            archive.writestr("sources.json", json.dumps(manifest))
        return sources.bundle(path.read_bytes(), sha256(b'{"version":1}').hexdigest())

    def test_synthetic_reference(self):
        self.assertEqual(self.bundle()[0], self.rows)
        self.assertEqual(sources.table(PAGE), ([3]*14, 20))
        self.assertEqual(self.compare(), [dict(stage=i, fp=2, fn=1, total=3) for i in range(1, 15)])

    def test_table_and_mean_pattern_are_separate(self):
        for text in (PAGE[:-3], PAGE+" 3", PAGE[:-2]+"3", PAGE.replace("8 9", "9 8"),
                     PAGE.replace("instance 61", "instance 51"), PAGE+PAGE):
            with self.subTest(text=text), self.assertRaises(ValueError):
                sources.table(text)
        with self.assertRaisesRegex(ValueError, "таблицей"):
            self.compare(PAGE.replace("3 20", "20 20"))
        with self.assertRaisesRegex(ValueError, "PDF"):
            sources.publication(b"%PDF-1.7\n")

    def test_wrong_zip_origin_or_missing_duplicate_entry(self):
        for change in (dict(origin=sources.CONTROL), dict(digest="0"*64), dict(copies=0), dict(copies=2)):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "author-stages"):
                self.bundle(**change)
        with self.assertRaisesRegex(ValueError, "реконструкц"):
            self.bundle(saved=b'{"version":2}')

    def test_reversed_errors_preserve_the_total(self):
        self.review[-1].update(fp=1, fn=2)
        with self.assertRaisesRegex(ValueError, "Этап 14.*fp"):
            self.compare()

    def test_same_class_changed_answers(self):
        self.review[0]["bits"] = self.rows[1]["bits"]
        with self.assertRaisesRegex(ValueError, "Этап 1.*№ 51"):
            self.compare()
        # If all copies are altered consistently, the canonical check is still required.
        self.rows[0]["bits"] = self.protocol["stages"][0]["bits"] = self.review[0]["bits"]
        with self.assertRaisesRegex(ValueError, "каноническая"):
            self.compare()

    def test_swapped_stages_and_wrong_structure(self):
        self.rows[0], self.rows[1] = self.rows[1], self.rows[0]
        with self.assertRaisesRegex(ValueError, "Этап 1.*D.*1"):
            self.compare()
        self.rows[0], self.rows[1] = self.rows[1], self.rows[0]
        self.review[4]["graph"][8] += 1
        with self.assertRaisesRegex(ValueError, "Этап 5.*S.*4"):
            self.compare()

    def test_invalid_types_lengths_and_duplicates(self):
        row = self.review[0]
        for change in (dict(bits="0"*149), dict(bits="2"*150), dict(graph=[1]*9),
                       dict(graph=[True]+row["graph"][1:]), dict(fn=True), dict(fp=2.0)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.review[0] = dict(row, **change)
                self.compare()
        self.review.pop()
        with self.assertRaisesRegex(ValueError, "14 этапов"):
            self.compare()
        with self.assertRaisesRegex(ValueError, "Повтор поля"):
            sources.decode(b'[{"D":[],"D":[]}]')


if __name__ == "__main__":
    unittest.main()
