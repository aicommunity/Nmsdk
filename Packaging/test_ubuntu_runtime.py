"""Compare six native executions on Ubuntu Base with the Linux network and desktop records."""
from pathlib import Path
import unittest

from layout import load, sha


DOC = Path(__file__).resolve().parents[1] / "Docs/ResearchPortal"


class UbuntuRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = load(DOC / "UbuntuRuntime.json")
        cls.build = load(DOC / "PublicReviewLinux.json")
        cls.previous = load(DOC / "LinuxDesktopFull.json")

    def test_isolated_roots_and_build(self):
        record = self.record
        self.assertEqual((record["scope"], record["version"]), ("runtime", self.build["source"]["version"]))
        self.assertIs(record["sharedKernel"], True)
        for key in ("installed", "cleanSystem", "releaseAuthorized"):
            self.assertIs(record[key], False)
        self.assertEqual(record["layout"], self.previous["installation"]["pin"])
        self.assertEqual(record["image"], load(DOC / "LinuxDesignerQueue.json")["image"])
        self.assertTrue(sha(record["guiZip"]))
        roots = load(DOC / "LinuxStartup.json")["ubuntu"]
        self.assertEqual(set(record["ubuntu"]), {"22.04", "24.04", "26.04"})
        expected = {name: self.build["identity"]["images"]["standard/" + name]["sha256"]
                    for name in ("NeuroModeler", "NeuroModelerConsole")}
        for release, row in record["ubuntu"].items():
            with self.subTest(release=release):
                for key in ("archive", "release", "sha256", "glibc"):
                    self.assertEqual(row[key], roots[release][key])
                self.assertEqual(row["binaries"], expected)
                self.assertEqual((row["python"], row["network"]), ("absent", "loopback-only"))
                self.assertEqual((row["xwayland"], row["scale"]), ("standalone", 1.25))
                for key in ("status", "tree", "shot"):
                    self.assertTrue(sha(row[key]))

    def test_recorders(self):
        client = self.build["direct"]["reports"]["client"]
        expected = {k: v for k, v in client["calculation"].items() if k != "unchanged"}
        self.assertEqual(expected["trace"], client["trace"])
        self.assertEqual((expected["rows"], expected["columns"], expected["maxError"]), (3200, 9, 0))
        for release, row in self.record["ubuntu"].items():
            for app in ("designer", "console"):
                with self.subTest(release=release, app=app):
                    result = row[app]
                    self.assertEqual(result["code"], 0)
                    self.assertTrue(sha(result["log"]))
                    self.assertEqual(result["inputs"], self.previous["source"])
                    self.assertEqual(result["signals"], expected)
