"""Isolation of the data made available to the first two interactive articles."""
import json
from pathlib import Path
import tempfile
import unittest

import pilot_data as pilot


class PilotDataTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.manifest = json.loads(pilot.APPROVED.read_bytes())
        self.files = pilot.extract(pilot.ROOT)
        for name, content in self.files.items():
            (self.root / name).write_bytes(content)

    def test_exact_files(self):
        pilot.check_directory(self.root, self.manifest)
        self.assertEqual(len(json.loads(self.files["Iris2022.json"])["authorRecords"]), 14)

    def test_replaced(self):
        for name, data in self.files.items():
            with self.subTest(name=name):
                (self.root / name).write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
                with self.assertRaisesRegex(ValueError, "unapproved"):
                    pilot.check_directory(self.root, self.manifest)
                (self.root / name).write_bytes(data)

    def test_omission(self):
        (self.root / "Fig5.dat").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            pilot.check_directory(self.root, self.manifest)

    def test_extra(self):
        for name in (".private", "catalog.json", "study.json"):
            with self.subTest(name=name):
                extra = self.root / name
                extra.write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "unexpected"):
                    pilot.check_directory(self.root, self.manifest)
                extra.unlink()

    def test_extra_directory(self):
        (self.root / "data").mkdir()
        with self.assertRaisesRegex(ValueError, "regular files"):
            pilot.check_directory(self.root, self.manifest)

    def test_extending_manifest_cannot_extend_scope(self):
        self.manifest["files"]["catalog.json"] = pilot.sha256(b"{}").hexdigest()
        (self.root / "catalog.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "unexpected"):
            pilot.check_directory(self.root, self.manifest)

    def test_archive_shape_and_kind(self):
        directory = self.root / "Bin/Configs/NeuronLab/References"
        directory.mkdir(parents=True)
        (directory / "Fig5.dat").write_bytes(self.files["Fig5.dat"])
        for key, value in (("rows", 3199), ("kind", "run"), ("hz", 1), ("version", 10)):
            data = json.loads(self.files["Fig5.json"])
            data[key] = value
            (directory / "Fig5.json").write_text(json.dumps(data), encoding="utf-8")
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "metadata"):
                pilot.extract(self.root)

    def test_omitted_iris_stage_and_private_fields(self):
        configs = self.root / "Bin/Configs"
        lab = configs / "NeuronLab/References"
        lab.mkdir(parents=True)
        for name in ["Fig5.json", "Fig5.dat"]:
            (lab / name).write_bytes(self.files[name])
        path = Path("Bin/Configs/StructuralTraining/Catalog/catalog.json")
        data = json.loads((pilot.ROOT / path).read_bytes())
        iris = next(row for row in data["projects"] if row["name"] == "Iris2022")
        iris["recorded"][0]["private"] = "unpublished"
        dst = self.root / path
        dst.parent.mkdir(parents=True)
        dst.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.files, pilot.extract(self.root))
        iris["recorded"].pop()
        dst.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            pilot.extract(self.root)


if __name__ == "__main__":
    unittest.main()
