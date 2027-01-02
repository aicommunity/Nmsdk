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
    def test_installed_lesson24(self):
        full = report("FullTrials")["systems"]["windows"]
        trial = report("WindowsPracticeFull")
        paired = report("PairedBuild")
        install = trial["installed"]
        self.assertEqual(install["archive"], full["archive"]["sha256"])
        for key in ("activation", "version", "files"):
            self.assertEqual(install[key], full["installation"][key])
        self.assertEqual(install["manifest"], full["installation"]["pin"])
        self.assertFalse(trial["releaseAuthorized"] or trial["serviceVisible"])
        self.assertEqual(trial["focusSource"], "installed-copy-rebased")
        self.assertEqual(trial["focus"]["exe"], report("WindowsFocus")["designer"])
        self.assertEqual([v["kind"] for v in trial["focus"]["views"]], ["watch", "designer"] * 2)
        cases = trial["cases"]
        original = cases["control"]
        self.assertEqual(original["sources"]["NCoursePulse.h"], install["header"])
        for key in ("control", "half"):
            case = cases[key]
            prior = paired["systems"]["windows"]["relink"]["measurements"][key]
            self.assertEqual(case["recipe"], trial["probe"]["recipe"])
            self.assertEqual(case["sources"], dict(original["sources"], **{"NCoursePulse.h": prior["header"]}))
            self.assertEqual(set(case["builds"]), {"NeuroModeler", "NeuroModelerConsole", "PublicRegistryProbe"})
            for name, result in case["builds"].items():
                self.assertEqual((result["compile"], result["link"]), (0, 0))
                if name != "PublicRegistryProbe":
                    self.assertEqual(result["identity"], f'NMSDK.DISTRIBUTION.v1|{name}|developer|0.0.0.24|{paired["source"]}|')
            self.assertEqual(case["gui"]["exe"], case["builds"]["NeuroModeler"]["binary"])
            self.assertEqual(case["gui"]["exit"], 0)
            self.assertEqual(case["source"], original["source"])
            self.assertNotEqual(case["source"], case["saved"])
            for project in (case["saved"], case["reopened"], case["gui"]["inputs"]):
                self.assertEqual(project, original["saved"])
            self.assertEqual(case["logs"], dict.fromkeys(("save", "reopen", "designer"), prior["traceSha256"]))
            self.assertEqual(case["gui"]["signal"], prior["traceSha256"])
            self.assertEqual(len(case["samples"]), 24)
            for i, (tick, time, value) in enumerate(case["samples"]):
                self.assertEqual(tick, i)
                self.assertAlmostEqual(time, i / 1000, delta=1e-12)
                amp = 0.75 if key == "control" else 0.375
                self.assertEqual(value, amp if (i - 2) % 8 < 3 else 0)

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
        self.check_archive(web)

    def check_archive(self, web):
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

    def test_installed_full24(self):
        trials = report("FullTrials")
        paired = (ROOT / "Docs/ResearchPortal/PairedBuild.json").read_bytes()
        self.assertEqual(trials["paired"], sha256(paired).hexdigest())
        self.assertFalse(any(trials[k] for k in ("releaseAuthorized", "cleanSystem", "externalDownload")))
        both = trials["systems"]
        ref = report("WindowsDesktopFull")
        for system in ("windows", "linux"):
            trial = both[system]
            media = report("PairedBuild")["systems"][system]["media"]
            self.assertEqual(trial["archive"], media["archives"]["Full"])
            self.assertFalse(trial["mediumMountedDuringLaunch"] or trial["releaseAuthorized"] or trial["cleanSystem"])
            self.assertEqual(trial["networkDisconnected"], system == "linux")
            initial = trial["installation"]
            self.assertEqual((initial["mode"], initial["previous"]), ("full", ""))
            for key, op, count in (("installation", "install", 0), ("check", "check", 1)):
                row = trial[key]
                self.assertTrue(row["ok"] and row["portal"] and row["developer"] and row["testPackage"])
                self.assertEqual((row["operation"], row["versionsBefore"]), (op, count))
                self.assertEqual(row["installed"], ref["installation"]["installed"])
                self.assertEqual((row["pin"], row["activation"]), (media["layout"], initial["activation"]))
                self.assertEqual((row["version"], row["files"], row["downloadBytes"]), ("0.0.0.24", media["files"], 0))
            self.assertEqual(trial["trees"]["installed"], dict(verified=media["files"], extra=[]))
            self.assertEqual(trial["trees"]["runtime"]["verified"], media["files"])
            self.assertEqual(trial["versions"], ["NeuroModelerConsole 0.0.0.24"] * 2)
            self.assertEqual(trial["source"], ref["source"])
            # Text logs retain native line endings. Compare file hashes within each OS.
            expected = ref["ConsoleFig5"] if system == "windows" else report("LinuxDesktopFull")["signals"]
            for name in ("console", "designer"):
                self.assertEqual(trial["signals"][name], expected)
            self.check_archive(trial["web"])
        self.assertEqual(both["windows"]["gui"]["exit"], 0)
        gui = both["linux"]["gui"]
        self.assertTrue(gui["completed"] and gui["screenshots"] and gui["mapped"])
        self.assertEqual((gui["exitCode"], gui["finalCode"]), (0, 0))
        self.assertEqual(both["linux"]["web"]["routes"], both["windows"]["web"]["routes"])
