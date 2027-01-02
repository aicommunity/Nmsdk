"""Cross-check the archived Full installation against build and Fig5 evidence."""
import json
from pathlib import Path
import unittest

DOC = Path(__file__).resolve().parents[1] / "Docs/ResearchPortal"


def report(name):
    return json.loads((DOC / (name + ".json")).read_bytes())


class LinuxDesktopFull(unittest.TestCase):
    def test_selection_and_installation(self):
        build = report("CoherentBuild")["systems"]["linux"]
        trial = report("LinuxDesktopFull")
        self.assertEqual(trial["archive"], build["components"]["Full"])
        initial, check = trial["installation"], trial["check"]
        self.assertEqual((initial["operation"], initial["mode"], initial["previous"], initial["versionsBefore"]),
                         ("install", "full", "", 0))
        self.assertEqual((check["operation"], check["versionsBefore"]), ("check", 1))
        self.assertEqual(check["activation"], initial["activation"])
        for row in (initial, check):
            self.assertTrue(row["ok"] and row["testPackage"])
            self.assertEqual((row["pin"], row["version"]), (build["componentLayout"], "0.0.0.21"))
            self.assertEqual((row["requested"], row["automatic"]), ("designer,examples", "console"))
            self.assertEqual(row["installed"], "designer,console,examples")
            self.assertFalse(row["portal"] or row["developer"])
            self.assertEqual((row["files"], row["downloadBytes"]), (2479, 0))
        for tree in ("installed", "runtime"):
            self.assertEqual(trial["trees"][tree]["verified"], initial["files"])
        self.assertEqual(trial["trees"]["installed"]["extra"], [])
        self.assertEqual(trial["trees"]["runtime"]["extra"], [
            ".nm-runtime", "Bin/Platform/Linux/NeuroModeler.ini",
            "Bin/Platform/Linux/NeuroModelerConsole.ini", "layout.json"])

    def test_display_and_measurement(self):
        trial = report("LinuxDesktopFull")
        self.assertFalse(trial["mediumMountedDuringLaunch"] or trial["releaseAuthorized"] or trial["cleanSystem"])
        self.assertTrue(trial["completed"])
        self.assertEqual((trial["exitCode"], trial["finalCode"]), (0, 0))
        self.assertEqual(trial["network"], "loopback-only")
        self.assertEqual(trial["session"]["XDG_SESSION_TYPE"], "wayland")
        self.assertFalse(trial["nativeWayland"])
        self.assertEqual((trial["xwayland"], trial["physicalScale"]), ("standalone", 1.25))
        self.assertIn("Bin/Platform/Linux/plugins/platforms/libqxcb.so", trial["mapped"])
        self.assertEqual(trial["mapped"]["Bin/Platform/Linux/NeuroModeler"],
                         "76fbdddf7ff28a08c500e38009d4f5f9719c5863a4aeff58cec14ea191fc498a")
        reference = report("NetworkBuild")["direct"]["L11-L12"]["reports"]["client"]
        self.assertEqual(trial["source"], reference["received"])
        self.assertEqual(trial["signals"], {k:v for k,v in reference["calculation"].items() if k != "unchanged"})
