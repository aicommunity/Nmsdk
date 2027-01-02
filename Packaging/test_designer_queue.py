"""Check the two independent public Designer processes and their frozen Fig5 runs."""
import hashlib
from pathlib import Path
import unittest

from layout import load, sha


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "Docs/ResearchPortal"


class DesignerQueueChecks:
    @classmethod
    def setUpClass(cls):
        cls.record = load(DOC / (cls.system + "DesignerQueue.json"))

    def test_build_and_inputs(self):
        record = self.record
        public = load(DOC / ("PublicReview" + self.system + ".json"))
        self.assertEqual(record["gui"], public["identity"]["images"]["standard/NeuroModeler"]["sha256"])
        installed = load(DOC / (self.system + "DesktopFull.json"))
        self.assertEqual(record["layout"], installed["installation"]["pin"])
        self.assertEqual((record["workstation"], record["scope"]), (self.station, "build-test"))
        for key in ("physicalScreen", "cleanSystem", "releaseAuthorized", "humanObservation"):
            self.assertIs(record[key], False)
        project = ROOT / "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
        names = ("project.ini", "Interface.xml", "Model_00.xml", "Parameters_00.xml", "README.md")
        self.assertEqual(record["inputs"], {
            n: hashlib.sha256((project / n).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for n in names
        })

    def test_separate_windows_and_late_receipt(self):
        r = self.record
        for key in ("restart", "portalRestart", "detached", "unchanged", "workerRetained"):
            self.assertIs(r[key], True)
        a, b = r["first"], r["second"]
        for key in ("pid", "id", "project"):
            self.assertNotEqual(a[0][key], b[0][key])
        self.assertNotEqual(a[0]["channels"][0]["channel"], b[0]["channels"][0]["channel"])
        self.assertEqual(len({s["revision"] for s in a+b}), 5)
        for states, amplitudes in ((a, [1, .5, .25]), (b, [1, .75])):
            first = states[0]
            self.assertEqual(first["label"], "Fig5")
            channel, = first["channels"]
            for i, (state, value) in enumerate(zip(states, amplitudes, strict=True)):
                self.assertEqual(state, dict(first, dirty=i > 0, revision=state["revision"],
                                             channels=[dict(channel, amplitude=value)]))
        receipt = r["receipt"]
        self.assertEqual(receipt, dict(a[1], applied=.5, command=receipt["command"], replayed=False))
        self.assertEqual(r["lateReplay"], dict(receipt, replayed=True))

    def test_snapshot_and_discharge_ticks(self):
        r = self.record
        previous = load(DOC / "BackgroundChecks.json")["validation"]
        left, right = r["results"]
        for field in ("run", "model", "request", "receipt", "sha256"):
            self.assertNotEqual(left[field], right[field])
        for run, state, key in ((left, r["first"][1], "edited"), (right, r["second"][0], "clean")):
            for field in ("model", "request", "receipt"):
                self.assertTrue(sha(run[field]))
            origin = {k: state[k] for k in ("id", "pid", "project", "revision", "dirty")}
            channel, = state["channels"]
            self.assertEqual(run["source"], dict(origin, channel=channel["channel"], amplitude=channel["amplitude"],
                                                 command=run["source"]["command"]))
            self.assertEqual({k: run[k] for k in previous[key]}, previous[key])
            self.assertEqual(run["input"], [[i, channel["amplitude"]] for edge in (800, 2400)
                                            for i in range(edge, edge+8)])
            markers = {"CSNM": [817, 2417], "IaF": [820, 2420]} if key == "clean" else {"CSNM": [], "IaF": []}
            self.assertEqual(run["markers"], markers)
        self.assertEqual(right["sha256"], load(DOC / "WindowsDesktopFull.json")["web"]["trace"])


class WindowsDesignerQueue(DesignerQueueChecks, unittest.TestCase):
    system, station = "Windows", "W08"

    def test_windows_runtime(self):
        self.assertEqual(self.record["image"], load(DOC / "PublicReviewWindows.json")["manifest"])
        self.assertEqual(self.record["qt"], "3333ba244c97264e3bd19db5953efa80a6e47aaced9d337ac3287ec718162b85")


class LinuxDesignerQueue(DesignerQueueChecks, unittest.TestCase):
    system, station = "Linux", "L12"

    def test_both_qt_runtimes(self):
        record = self.record
        self.assertEqual((record["display"], record["scale"]), ("Xwayland", 1.25))
        self.assertEqual(record["image"], "f85018cc80bdd39121572bdff34398490f0daea62fedb9a9f6ca2096cbbe9f59")
        self.assertTrue(sha(record["screenshot"]))
        prefix = "Bin/Platform/Linux/"
        installed = load(DOC / "LinuxDesktopFull.json")["mapped"]
        modules = {name.removeprefix(prefix): pin for name, pin in installed.items()
                   if name != prefix + "NeuroModeler"}
        self.assertEqual(len(modules), 16)
        self.assertIn("lib/libQt6XcbQpa.so.6", modules)
        self.assertEqual(record["qt"], modules["plugins/platforms/libqxcb.so"])
        self.assertEqual(record["mapped"], [modules, modules])

    def test_numeric_results_across_platforms(self):
        windows = load(DOC / "WindowsDesignerQueue.json")
        self.assertEqual(self.record["inputs"], windows["inputs"])
        for linux, win in zip(self.record["results"], windows["results"], strict=True):
            for field in ("amplitude", "ticks", "input", "markers", "sha256", "responses_sha256",
                          "max_abs_errors", "matchesArchive"):
                self.assertEqual(linux[field], win[field], field)
