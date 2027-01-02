"""Verify installed Windows results against the network trial and original Fig5 archive."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]


def report(name):
    return json.loads((ROOT / "Docs/ResearchPortal" / (name + ".json")).read_bytes())


class WindowsDesktopFull(unittest.TestCase):
    def test_complete(self):
        build = report("CoherentBuild")["systems"]["windows"]
        trial = report("WindowsDesktopFull")
        self.assertEqual(trial["archive"], build["components"]["Full"])
        initial = trial["installation"]
        self.assertEqual((initial["mode"], initial["previous"]), ("full", ""))
        parts = "designer,console,examples,course,publications,control,compute,developer"
        for key, op, count in (("installation", "install", 0), ("check", "check", 1)):
            row = trial[key]
            self.assertTrue(row["ok"] and row["portal"] and row["developer"] and row["testPackage"])
            self.assertEqual((row["operation"], row["versionsBefore"]), (op, count))
            self.assertEqual((row["requested"], row["installed"], row["automatic"]), (parts, parts, ""))
            self.assertEqual((row["pin"], row["activation"]), (build["componentLayout"], initial["activation"]))
            self.assertEqual((row["version"], row["files"], row["downloadBytes"]), ("0.0.0.21", 2612, 0))
        self.assertFalse(any(trial[k] for k in ("mediumMountedDuringLaunch", "cleanSystem",
                                                "networkDisconnected", "releaseAuthorized")))
        self.assertEqual(trial["trees"]["installed"], dict(verified=2612, extra=[]))
        extra = ["Bin/Platform/" + platform + "/" + exe + ".ini"
                 for platform in ("Developer-Win", "Win") for exe in ("NeuroModeler", "NeuroModelerConsole")]
        self.assertEqual(trial["trees"]["runtime"], dict(verified=2612, extra=[".nm-runtime", *extra, "layout.json"]))

    def test_designer_and_console(self):
        trial = report("WindowsDesktopFull")
        self.assertEqual(trial["versions"], ["NeuroModelerConsole 0.0.0.21"] * 2)
        self.assertEqual(trial["gui"]["exit"], 0)
        ref = report("NetworkBuild")["direct"]["W08-L12"]["reports"]["client"]["calculation"]
        for key in ("ConsoleFig5", "DesignerFig5"):
            self.assertEqual(trial[key], {k:v for k,v in ref.items() if k != "unchanged"})
            self.assertEqual(trial[key]["trace"], report("LinuxDesktopFull")["signals"]["trace"])

    def test_portal_archive_time_boundaries(self):
        web = report("WindowsDesktopFull")["web"]
        self.assertEqual(set(web["routes"]), {"/", "/course.json", "/ScienceCatalog.json", "/dispatch.js"})
        self.assertTrue(web["matchesArchive"])
        self.assertEqual(web["states"], ["paused", "completed"])
        self.assertEqual((web["rows"], web["hz"]), (3200, 8000))
        raw = (ROOT / "Bin/Configs/NeuronLab/References/Fig5.dat").read_bytes()
        trace = bytearray(zlib.decompress(raw[4:]))
        self.assertEqual(sha256(trace).hexdigest(), web["archive"])
        errors = []
        for tick in range(3200):
            offset = 72 * tick + 8
            old, = struct.unpack_from("<d", trace, offset)
            self.assertEqual(old, tick / 8000 + 1 / 8000)
            end = (tick + 1) / 8000
            errors.append(abs(end - old))
            struct.pack_into("<d", trace, offset, end)
        self.assertEqual(web["changed"], [0, sum(bool(x) for x in errors)] + [0]*7)
        self.assertEqual(web["errors"], [0, max(errors)] + [0]*7)
        self.assertEqual(sha256(trace).hexdigest(), web["trace"])
