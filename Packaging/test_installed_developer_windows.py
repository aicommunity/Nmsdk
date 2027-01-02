"""Offline consistency checks for the installed Windows Full 0.0.0.21 trial."""
import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def receipt(name):
    return json.loads((ROOT / "Docs" / "ResearchPortal" / (name + ".json")).read_text("utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


class InstalledDeveloperWindows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = receipt("InstalledDeveloperWindows")
        cls.variants = cls.proof["variants"]
        cls.reference = receipt("CoherentBuild")
        cls.windows = cls.reference["systems"]["windows"]

    def test_origin(self):
        installation = receipt("WindowsDesktopFull")["installation"]
        kit = self.proof["installed"]
        self.assertEqual(self.proof["archiveSha256"],
                         "1743a77b807b4c4cc827ef3300fa213794e4b7f03aedd5258c077df7705b035a")
        for key in ("cleanSystem", "physicalScreen", "releaseAuthorized"):
            self.assertIs(self.proof[key], False)
        for key in ("activation", "files", "version"):
            self.assertEqual(kit[key], installation[key])
        self.assertEqual(kit["manifest"], installation["pin"])
        self.assertEqual(kit["kit"], installation["installed"])
        self.assertEqual(kit["archive"], self.windows["components"]["Full"]["sha256"])
        self.assertEqual(kit["probe"], self.windows["preflight"])
        probe = self.proof["preflight"]
        self.assertEqual(probe["searchedLibraries"], 18)
        self.assertIs(probe["executed"], False)
        for phase in ("compile", "link"):
            self.assertEqual(probe[phase]["exit"], 0)

    def test_only_output_multiplier_changed(self):
        self.assertEqual(set(self.variants), {"control", "half"})
        original = self.variants["control"]["build"]["sources"]
        header = (ROOT / "Developer/PulseExample/NCoursePulse.h").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(digest(header), self.proof["installed"]["header"])
        self.assertEqual(digest(header), original["NCoursePulse.h"])
        self.assertEqual(header.count(b"Output(0, 0) = output;"), 1)
        modified = header.replace(b"Output(0, 0) = output;", b"Output(0, 0) = 0.5 * output;")
        self.assertEqual(self.variants["half"]["build"]["sources"],
                         {**original, "NCoursePulse.h": digest(modified)})

    def test_rebuilt_applications(self):
        for name, trial in self.variants.items():
            with self.subTest(name=name):
                build = trial["build"]
                self.assertEqual(build["release"], "0.0.0.21")
                self.assertEqual(build["snapshot"], self.reference["source"]["snapshot"])
                self.assertEqual(build["recipeSha256"], self.proof["preflight"]["recipe"])
                apps = build["builds"]
                self.assertEqual(set(apps), {"NeuroModeler", "NeuroModelerConsole", "PublicRegistryProbe"})
                for app, steps in apps.items():
                    for phase in ("compile", "link"):
                        self.assertEqual(steps[phase]["exit"], 0)
                    self.assertRegex(steps["link"]["binarySha256"], r"^[0-9a-f]{64}$")
                    if app != "PublicRegistryProbe":
                        self.assertEqual(steps["link"]["identity"],
                                         f"NMSDK.DISTRIBUTION.v1|{app}|developer|0.0.0.21|{build['snapshot']}|")
                self.assertEqual(trial["gui"]["exe"], apps["NeuroModeler"]["link"]["binarySha256"])
                self.assertEqual(trial["gui"]["exit"], 0)
                self.assertEqual(trial["registry"],
                                 "Verified 325 classes, 324 guide rows, 9648 property bindings and Qt resources")
                for line in ("Errors: 0", "Warnings: 0", "Configuration is VALID"):
                    self.assertIn(line, trial["validation"])

    def test_saved_project(self):
        common = self.variants["control"]["inputs"]
        self.assertEqual(common, self.variants["half"]["inputs"])
        source, saved = common["source"], common["save"]
        self.assertEqual(len(source), 5)
        self.assertEqual(set(source), set(saved))
        self.assertEqual({k for k in saved if source[k] != saved[k]},
                         {"Model_00.xml", "Parameters_00.xml", "project.ini"})
        for key in ("reopen", "designer"):
            self.assertEqual(common[key], saved)
        for trial in self.variants.values():
            self.assertEqual(trial["gui"]["inputs"], saved)

    def test_signals(self):
        for name, amplitude in (("control", 0.75), ("half", 0.375)):
            trial = self.variants[name]
            series = trial["recording"]
            checksum = digest(series.encode("ascii"))
            self.assertEqual(checksum, self.windows["traces"][name])
            self.assertEqual(trial["signals"], dict.fromkeys(("save", "reopen", "designer"), checksum))
            self.assertEqual(trial["gui"]["signal"], checksum)
            rows = series.splitlines()
            self.assertEqual(len(rows), 24)
            for i, row in enumerate(rows):
                tick, seconds, value = row.split()
                self.assertEqual(int(tick), i)
                self.assertAlmostEqual(float(seconds), i / 1000, places=12)
                self.assertEqual(float(value), amplitude if 2 <= i % 8 <= 4 else 0)

    def test_course_pairs(self):
        portal = self.proof["portal"]
        self.assertEqual(portal["revision"], "752b5d00af91b924653ac8550fd0eb5a53ee6f69")
        self.assertEqual(set(portal["browsers"]), {"chromium", "firefox"})
        pairs = [[self.variants[k]["signals"][run] for k in ("control", "half")]
                 for run in ("save", "designer")]
        for report in portal["browsers"].values():
            self.assertEqual(report["status"], "passed")
            self.assertEqual(report["transport"], "portal")
            self.assertIs(report["localFilesOnly"], True)
            self.assertEqual(report["signals"], pairs)
