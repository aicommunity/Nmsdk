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
