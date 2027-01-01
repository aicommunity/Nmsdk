"""Check the real-application trial's input gates and the numerical control."""
from pathlib import Path
import contextlib
import io
import tempfile
import unittest
import zipfile

from accept_full import extract, options, pulse
from accept_upgrade import increasing
from layout import measure


class FullTrial(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_launch_mode_must_be_unambiguous(self):
        required = ["--target","linux-x64-qt6","--full","Full.zip","--full-sha256","a"*64,
                    "--approved","b"*64,"--out",str(self.root/"trial")]
        launcher = ["--launcher","NeuroModelerLauncher"]
        pin = ["--launcher-sha256","c"*64]
        self.assertTrue(options(required+["--embedded"]).embedded)
        self.assertFalse(options(required+launcher+pin).embedded)
        for extra in ([], launcher, pin, launcher+["--launcher-sha256","bad"], ["--embedded",*launcher,*pin],
                      ["--embedded",*pin]):
            with self.subTest(extra=extra), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                options(required+extra)

    def test_upgrade_requires_two_ordered_test_versions(self):
        increasing("0.0.0.2", "0.0.0.10")
        for a,b in [("1.2.4.2","0.0.0.3"),("0.0.0.0","0.0.0.1"),("0.0.0.1","0.0.0.1"),
                    ("0.0.0.3","0.0.0.2"),("0.0.0.2","0.0.0.03"),("0.0.0.1","1.2.4.3")]:
            with self.subTest(a=a,b=b), self.assertRaises(ValueError):
                increasing(a,b)

    def test_exact_members_and_pin_before_extraction(self):
        bundle = self.root / "Full.zip"
        names = ["NeuroModelerSetup", "layout.json", "payload/base.zip", "payload/developer.zip"]
        with zipfile.ZipFile(bundle, "x") as archive:
            for name in names:
                archive.writestr(name, b"example")
        pin = measure(bundle)[1]
        path = self.root / "medium"
        with self.assertRaises(ValueError):
            extract(bundle, "1"*64, "linux-x64-qt6", path)
        self.assertFalse(path.exists())
        self.assertEqual(extract(bundle, pin, "linux-x64-qt6", path).read_bytes(), b"example")
        with zipfile.ZipFile(bundle, "a") as archive:
            archive.writestr("payload/extra", b"unrelated")
        other = self.root / "other"
        with self.assertRaises(ValueError):
            extract(bundle, measure(bundle)[1], "linux-x64-qt6", other)
        self.assertFalse((other / "NeuroModelerSetup").exists())

    def test_stimulus_and_counterexamples(self):
        output = self.root / "Stimulus.Output.txt"
        rows = [f"{i} {i/1000} {0.75 if i in (2,3,4,10,11,12,18,19,20) else 0}" for i in range(24)]
        output.write_text("\n".join(rows), encoding="utf-8")
        self.assertEqual(pulse(output), 24)
        for sample in (rows[:-1], rows + rows[:1], rows[:2] + ["2 0.002 0"] + rows[3:],
                       rows[:5] + ["5 0.005 0.75"] + rows[6:], ["0 nan 0"] + rows[1:]):
            output.write_text("\n".join(sample), encoding="utf-8")
            with self.assertRaises(ValueError):
                pulse(output)


if __name__ == "__main__":
    unittest.main()
