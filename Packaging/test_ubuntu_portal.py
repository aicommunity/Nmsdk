"""Compare responses in Ubuntu Base with the public portal and the original Fig5 run."""
from hashlib import sha256
from pathlib import Path
import unittest

from layout import load, sha


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "Docs/ResearchPortal"


class UbuntuPortal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trial = load(DOC / "UbuntuPortal.json")
        cls.build = load(DOC / "PublicReviewLinux.json")
        cls.runtime = load(DOC / "UbuntuRuntime.json")

    def test_portal_resources(self):
        record = self.trial
        self.assertEqual(record["scope"], "runtime")
        for field in ("cleanSystem", "installed", "releaseAuthorized"):
            self.assertIs(record[field], False)
        self.assertEqual((record["image"], record["imageFiles"]), (self.runtime["image"], 57))
        reference = self.build["review"]["standard"]
        fields = ("profile", "snapshot", "policy", "version", "exeSha256")
        self.assertEqual(record["build"], {k: reference[k] for k in fields})
        expected = load(ROOT / "Packaging/Inputs.json")["embedded"]
        # The Ubuntu HTTP run predates the offline boundary lesson. Compare its
        # exact historical response to the matching immutable distribution.
        shared = load(DOC / "SharedBuild.json")
        self.assertEqual(shared["source"], reference["snapshot"])
        archived = shared["webChanges"]["Portal/Content/course/course-developer.js"]
        self.assertEqual(archived, "651b57d318050d86218eee1f533179eb8dd9c3b9a55d71715ef413ac041c8b24")
        expected["/course-developer.js"] = archived
        # The recorded .24 response predates direct tick navigation.
        dispatch = load(ROOT / "Packaging/WebTrial.json")["source"]["dispatch.js"]
        self.assertEqual(dispatch, "70302b946a4b107ab2356639aadc947175a11a2ae99110354d405d4147e8b8cf")
        expected["/dispatch.js"] = dispatch
        html = (ROOT / "App/ResearchPortal/web/index.html").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(html).hexdigest(), expected["/index.html"])
        online = html.replace(b'data-dispatch="off"', b'data-dispatch="on"')
        expected["/"] = expected["/index.html"] = sha256(online).hexdigest()
        expected["/archive/Iris2022.json"] = load(DOC / "PilotData.json")["files"]["Iris2022.json"]
        # The HTTP archive combines the metadata with 3,200 rows from Fig5.dat.
        expected["/archive/Fig5.json"] = "06de9d528202532f6307088fc1b9650b6dcbe8720d690e8ea2cfe519fa1d00cf"
        self.assertEqual(record["resources"], expected)
        self.assertEqual(len(expected), reference["requests"]["workspace"])

    def test_paused_submission_and_retry(self):
        roots = self.runtime["ubuntu"]
        self.assertEqual(set(self.trial["ubuntu"]), set(roots))
        commands = set()
        for version, case in self.trial["ubuntu"].items():
            with self.subTest(version=version):
                for key in ("glibc", "network"):
                    self.assertEqual(case[key], roots[version][key])
                self.assertEqual(case["archive"], roots[version]["sha256"])
                self.assertIs(case["python"], False)
                replies = case["responses"]
                start, resume = case["command"], case["proceed"]
                queue = start["queue"]
                self.assertTrue(sha(queue))
                self.assertEqual(replies["empty"], dict(ok=True, queue=queue, runs=[]))
                self.assertEqual(start, dict(action="submit", experiment="neuron:variant:Fig5",
                                             command=start["command"], queue=queue, paused=True))
                key = replies["submit"]["id"]
                self.assertEqual(resume, dict(action="resume", id=key, queue=queue, command=resume["command"]))
                commands.update([start["command"], resume["command"]])
                for name in ("submit", "resume", "again"):
                    self.assertEqual(replies[name], dict(ok=True, id=key))
                paused, = replies["paused"]["runs"]
                self.assertEqual(replies["paused"]["queue"], queue)
                self.assertEqual((paused["id"], paused["experiment"], paused["state"], paused["ticks"]),
                                 (key, start["experiment"], "paused", 0))
                done, = replies["done"]["runs"]
                self.assertTrue(sha(done["receiptSha256"]))
                self.assertEqual(done, dict(paused, state="completed", ticks=3200, receiptSha256=done["receiptSha256"]))
                self.assertEqual(replies["done"], dict(ok=True, queue=queue, runs=[done]))
                self.assertEqual(replies["final"], replies["done"])
        self.assertEqual(len(commands), 6)

    def test_control_signals(self):
        expected = load(DOC / "BackgroundChecks.json")["validation"]["clean"]
        engine = self.build["identity"]["images"]["standard/NeuroModelerConsole"]["sha256"]
        for case in self.trial["ubuntu"].values():
            self.assertEqual(case["signals"], dict(engine_sha256=engine, ticks=3200, peak_ticks=[913, 924],
                                                    sha256=expected["sha256"],
                                                    max_abs_errors=expected["max_abs_errors"]))
