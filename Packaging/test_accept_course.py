"""Check the C++17 exercise inputs without invoking compilers or the installer."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import accept_course as course
from layout import digest, document


class Example(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.sample, self.out = self.root / "example", self.root / "new"
        self.layout = self.root / "layout.json"
        files = {f:b"text" for f in ("CMakeLists.txt", "tests/Shape.cpp", "Factory.h", "Factory.cpp",
                                    "NCoursePulse.h", "DeveloperLibrary.h", "SourceVersion.json")}
        files["PulseShape.h"] = b"if (i < static_cast<unsigned>(width))"
        course.copy_for_build(self.sample, files)
        self.index = dict(version="0.0.0.7", schema=1, files={
            course.PREFIX+k:dict(sha256=digest(v), size=len(v), part="developer", executable=False)
            for k,v in files.items()})
        self.pin = self.write_index()

    def write_index(self):
        raw = document(self.index)
        self.layout.write_bytes(raw)
        return digest(raw)

    def modular(self, label="0.0.0.9"):
        self.index.update(version="0.0.0.20", schema=3, distribution="components",
                          parts={"developer": dict(path="payload/developer.zip", size=12345,
                                                   sha256=digest(b"archive"))})
        # A Lite medium has no local payload. Only the installed sample is read.
        raw = document(dict(applicationLabel=label))
        (self.sample / "SourceVersion.json").write_bytes(raw)
        self.index["files"][course.PREFIX+"SourceVersion.json"].update(size=len(raw), sha256=digest(raw))
        return self.write_index()

    def test_components_keeps_media_and_application_versions_separate(self):
        for label in ("0.0.0.9", "0.0.0.7"):
            with self.subTest(label=label):
                pin = self.modular(label)
                info, inputs = course.verified_example(self.layout, pin, self.sample)
                self.assertEqual(info, dict(schema=3, version="0.0.0.20", applicationLabel=label))
                self.assertEqual(course.example(self.layout, pin, self.sample), ("0.0.0.20", inputs))
                course.check_copy(self.sample, inputs)
        self.assertFalse((self.root / "payload").exists())

    def test_components_rejects_wrong_medium_or_selection_record(self):
        self.modular()
        doc = self.index
        for invalid in (dict(doc, schema=2), dict(doc, schema=3.0), dict(doc, schema=1),
                        dict(doc, distribution="standalone"), dict(doc, parts={}),
                        dict(doc, parts={"developer": dict(doc["parts"]["developer"], path="payload/base.zip")}),
                        dict(choices=128, layout=doc)):
            self.index = invalid
            with self.assertRaises(ValueError):
                course.example(self.layout, self.write_index(), self.sample)
        self.index = doc
        with self.assertRaisesRegex(ValueError, "application label"):
            course.example(self.layout, self.modular("invalid"), self.sample)

    def test_components_rejects_modified_inputs_before_compiling(self):
        pin = self.modular()
        with self.assertRaisesRegex(ValueError, "digest"):
            course.example(self.layout, self.pin, self.sample)
        blob = document(self.index) + b"\n"
        self.layout.write_bytes(blob)
        with self.assertRaisesRegex(ValueError, "index"):
            course.example(self.layout, digest(blob), self.sample)
        row = self.index["files"][course.PREFIX+"CMakeLists.txt"]
        for invalid in (dict(part="designer"), dict(executable=True), dict(executable=0),
                        dict(size=1), dict(sha256=digest(b"modified"))):
            with patch.dict(row, invalid), self.assertRaises(ValueError):
                course.run(self.layout, self.write_index(), self.sample, self.out)
        self.assertEqual(self.write_index(), pin)
        (self.sample / "extra.cmake").write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "Unexpected installed item"):
            course.run(self.layout, pin, self.sample, self.out)
        self.assertFalse(self.out.exists())

    def test_isolated_copy(self):
        _, inputs = course.example(self.layout, self.pin, self.sample)
        course.copy_for_build(self.out, inputs)
        file = "PulseShape.h"
        changed = course.extra_tick(inputs[file])
        self.assertIn(b"i <=", changed)
        (self.out / file).write_bytes(changed)
        course.check_copy(self.sample, inputs)
        with self.assertRaises(ValueError):
            course.check_copy(self.out, inputs)
        with self.assertRaises(ValueError):
            course.extra_tick(inputs[file] * 2)

    def test_wrong_version_and_unknown_file(self):
        with self.assertRaises(ValueError):
            course.example(self.layout, "a"*64, self.sample)
        self.index["version"] = "1.2.3.4"
        with self.assertRaises(ValueError):
            course.example(self.layout, self.write_index(), self.sample)
        self.index["version"] = "0.0.0.7"
        (self.sample / "local.cmake").write_bytes(b"extra")
        with self.assertRaises(ValueError):
            course.example(self.layout, self.write_index(), self.sample)

    def test_preflight_leaves_no_copy(self):
        with patch("accept_course.shutil.which", return_value=None):
            with self.assertRaisesRegex(ValueError, "prepared CMake"):
                course.run(self.layout, self.pin, self.sample, self.out)
        self.assertFalse(self.out.exists())
        with self.assertRaises(ValueError):
            course.run(self.layout, self.pin, self.sample, self.sample / "out")
        (self.sample / "Factory.cpp").write_bytes(b"edit")
        with self.assertRaisesRegex(ValueError, "content"):
            course.run(self.layout, self.pin, self.sample, self.out)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
