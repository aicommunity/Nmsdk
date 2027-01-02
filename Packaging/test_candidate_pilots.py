"""Cross-check live browser and interruption records against the paired build and author data."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "Docs/ResearchPortal"


def read(path):
    return json.loads(path.read_bytes())


class PilotChecks:
    def test_fig5_practice(self):
        trial = self.runs["fig5"]
        self.assertEqual(trial["status"], "passed")
        self.assertEqual(trial["binaries"], self.programs)
        previous = read(DOC / "Fig5PilotChecks.json")["practice"][trial["browser"]]["cases"]
        ids = set()
        for name, tick, count in (("D", 2400, 2), ("E", 2401, 4)):
            case = trial["cases"][name]
            original, replay = case["primary"], case["replay"]
            self.assertEqual((original["actor"], replay["actor"]), ("browser", "replay"))
            self.assertEqual((replay["comparison"], replay["replayOf"]), ("match", original["id"]))
            self.assertEqual(original["changeTick"], tick)
            self.assertEqual(len(original["events"]), count)
            for key in ("traceSha256", "signals", "changeTick", "events", "matchesArchive"):
                self.assertEqual(original[key], previous[name]["primary"][key])
                self.assertEqual(replay[key], original[key])
            ids.update([original["id"], replay["id"]])
        self.assertEqual(len(ids), 4)

    def test_iris_series(self):
        result = self.runs["iris"]
        archive = read(ROOT / "App/ResearchPortal/data/Iris2022.json")
        self.assertEqual((result["browser"], result["status"]), ("firefox", "passed"))
        for key in ("dispatcher", "portal", "engine"):
            self.assertEqual(result[key], self.programs["console" if key == "engine" else key])
        first, retry = result["messages"]
        self.assertEqual(first, retry)
        self.assertEqual(first, dict(action="irisStart", queue=result["queue"], command=result["id"], after=""))
        run = result["run"]
        self.assertEqual((run["id"], run["state"], run["partial"]), (result["id"], "completed", 0))
        self.assertEqual(run["engineSha256"], result["engine"])
        observed = result["measurement"]
        self.assertEqual((observed["runId"], observed["engineSha256"], observed["receiptSha256"]),
                         (run["id"], run["engineSha256"], run["receiptSha256"]))
        self.assertEqual((observed["decisions"], observed["structures"]), (2100, 140))
        self.assertEqual(set(observed["outputs"]), {f"output_data{i}.txt" for i in range(1, 15)})
        self.assertEqual(run["stages"], archive["authorRecords"])
        self.assertEqual(len(run["stages"]), 14)
        expected = "0"*50 + "1"*50 + "0"*50
        errors = []
        for stage in run["stages"]:
            self.assertRegex(stage["bits"], r"^[01]{150}$")
            self.assertEqual((len(stage["D"]), len(stage["S"])), (5, 5))
            errors.append(sum(a != b for a,b in zip(stage["bits"], expected)))
        self.assertEqual(errors, archive["publishedErrors"])

    def test_receipt_required(self):
        for browser in ("chromium", "firefox"):
            trial = self.runs["missingReceipt"][browser]
            self.assertEqual(trial["binaries"], self.programs)
            self.assertEqual(trial["status"], "passed")
            run, = trial["runs"]
            self.assertEqual((run["ticks"], run["state"], run["receiptSha256"]), (3200, "failed", ""))
            self.assertEqual([v["width"] for v in trial["views"]], [320, 1360])
            for view in trial["views"]:
                self.assertIn("Результат не подтверждён", view["text"])
                self.assertEqual("Подготовить расчёт" in view["text"], view["member"] == run["owner"])


class CandidatePilots(PilotChecks, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = read(DOC / "CandidateBuild.json")
        cls.runs = cls.build["pilots"]
        cls.programs = cls.build["direct"]["W08-L12"]["info"]["client"]["binaries"]

    def test_interrupted_worker(self):
        trial = self.runs["interrupted"]
        direct = self.build["direct"]["L11-L12"]
        self.assertEqual(trial["binaries"], direct["info"]["serve"]["binaries"])
        self.assertEqual((trial["status"], trial["restarts"]), ("passed", 2))
        self.assertEqual(trial["calculation"], direct["reports"]["client"]["calculation"])
        self.assertEqual(len(trial["runs"]), 2)
        by_id = {run["id"]: run for run in trial["runs"]}
        old, fresh = by_id[trial["original"]], by_id[trial["replacement"]]
        self.assertEqual((old["state"], old["receiptSha256"]), ("failed", ""))
        self.assertEqual((fresh["state"], fresh["ticks"]), ("completed", 3200))
        self.assertTrue(fresh["receiptSha256"])
