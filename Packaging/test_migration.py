"""Check migration refusals and numerical comparison without launching either version."""
from pathlib import Path
import shutil
import tempfile
import unittest

from accept_actual import check_bundle, check_variant, inventory, transfer, unpack_old


class Migration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "Old"
        self.project = self.source / "Work01/Project"
        self.project.mkdir(parents=True)
        self.pointer = b"<ParametersFileName>../Shared/Parameters_00.xml</ParametersFileName>"
        (self.project / "project.ini").write_bytes(self.pointer)
        self.shared = self.source / "Work01/Shared/Parameters_00.xml"
        self.shared.parent.mkdir()
        self.shared.write_bytes(b"sample")

    def test_unknown_installer_not_read_as_archive(self):
        file = self.root / "Setup.exe"
        file.write_bytes(b"unapproved")
        with self.assertRaisesRegex(ValueError, "Unexpected size"):
            unpack_old(file, self.root / "Never")
        self.assertFalse((self.root / "Never").exists())

    def test_idempotence_and_conflict(self):
        approved = inventory(self.source)
        target = self.root / "Copy"
        shutil.copytree(self.source, target)
        self.assertEqual(transfer(self.source, approved, target), "identical")
        note = target / "edit.txt"
        note.write_bytes(b"retain")
        with self.assertRaisesRegex(ValueError, "Destination conflict"):
            transfer(self.source, approved, target)
        self.assertEqual(note.read_bytes(), b"retain")
        self.assertEqual(inventory(self.source), approved)
        self.shared.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Source revision changed"):
            transfer(self.source, approved, self.root / "Absent")
        self.assertFalse((self.root / "Absent").exists())

    def test_external_reference_checked_before_copy(self):
        check_bundle(self.source)
        (self.project / "project.ini").write_bytes(self.pointer * 2)
        with self.assertRaisesRegex(ValueError, "external dependency"):
            check_bundle(self.source)
        (self.project / "project.ini").write_bytes(self.pointer)
        self.shared.unlink()
        with self.assertRaises(FileNotFoundError):
            check_bundle(self.source)

    def test_changed_amplitude_must_reach_the_recording(self):
        folder = self.project / "StatisticLog"
        folder.mkdir()
        signal = folder / "PGenerator.Output.txt"
        rows = [[i / 8000] + [0.] * 7 + [float(i < 16)] for i in range(3200)]
        correct = [f"{i} {r[0]} {r[8]*.5}" for i, r in enumerate(rows)]
        signal.write_text("\n".join(correct), encoding="utf-8")
        self.assertEqual(check_variant(self.project, rows)["highTicks"], 16)
        for sample in (["0 0 1"] + correct[1:], correct[:-1], ["0 nan 0.5"] + correct[1:]):
            signal.write_text("\n".join(sample), encoding="utf-8")
            with self.assertRaises(ValueError):
                check_variant(self.project, rows)


if __name__ == "__main__":
    unittest.main()
