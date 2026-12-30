"""Cross-check worker receipts against the earlier in-process Fig5 exercise."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

DOC = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal"
CASES = ("fixed", "interactive", "cancel", "duplicate", "foreign", "resume", "changed", "shrink", "early", "cancelAppend")
EMPTY = sha256(b"").hexdigest()
COLUMNS = ["t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
           "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"]


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def read(name):
    return json.loads((DOC / (name + "Checks.json")).read_bytes())


def reconstruct(shared, platform, snapshot, exercise):
    """Derive each machine-dependent hash from the input, schedule and observed trace."""
    report = deepcopy(shared)
    engine = platform["binaries"]["NeuroModelerConsole"]
    report["engineSha256"] = engine
    for number, name in enumerate(CASES, 5):
        row = report["cases"][name]
        job = deepcopy(exercise)
        job["run"].update(runId=str(number), execution="background", initiatedBy="browser")
        job["initial"].update(engineSha256=engine, snapshotSha256=snapshot)
        if name == "fixed":
            job["run"]["mode"] = "fixed"
            job["initial"]["publication"] = "neuron:publication:2022"
            job["channels"][0]["controls"] = []
        job.update(changes=[], changeCount="0")
        identity = dict(runId=str(number), channelId="1", instanceId="4")
        ticks = int(row["ticks"])
        manifest = dict(identity, version=1, columns=COLUMNS, encoding="binary64-le", timeUnit="s",
                        potentialUnit="1", frequencyHz=8000, ticks=ticks, bytes=ticks * 72,
                        requestSha256=digest(job), traceSha256=row["traceSha256"])
        if name != "fixed":
            plan = [dict(commandId=e["commandId"], actor=e["actor"], target=e["target"], channelId="1",
                         tick=e["completedTicks"], value=e["accepted"], runId=str(number))
                    for e in exercise["changes"]] if row["scheduled"] else []
            for key, commands in (("initialPause", []), ("scheduledPause", plan)):
                if name == "early" or (key == "scheduledPause" and
                                       name not in ("interactive", "cancel", "changed", "shrink")):
                    require(key not in row, name + " unexpected pause")
                    continue
                paused = dict(identity, version=1, ticks=0, state="paused", seconds=0,
                              applied=0, scheduled=len(commands), scheduleSha256=digest(commands))
                require(paused == row[key], name + " premature event or invalid pause")
                row[key]["journalSha256"] = digest(job)
            result = dict(job, changes=row["changes"], changeCount=str(len(row["changes"])))
            manifest.update(version=2, journalSha256=digest(result), scheduleSha256=digest(plan),
                            outcome=row["outcome"], diagnosticSha256=sha256(row.get("diagnostic", "").encode()).hexdigest())
        row["artifactSha256"] = digest(manifest)
    return report


def verify(data):
    exercise = read("TickJournal")
    integration = read("Integration")["observed"]["full_trace_sha256"]
    shared = data["shared"]
    require(shared["ok"] and shared["firstDifference"] is None and set(shared["cases"]) == set(CASES),
            "Нужны все десять проверок консольного исполнителя")
    first = shared["firstChangeFromFixed"]
    require(first["tick"] == 800 and first["column"] == COLUMNS[2] and first["reference"] != first["actual"],
            "Первое расхождение должно быть на такте 800")
    fixed = shared["cases"]["fixed"]
    changed = shared["cases"]["interactive"]
    require(fixed["traceSha256"] == integration["original"] != changed["traceSha256"],
            "Не совпала исходная запись этапа 06")
    for number, name in enumerate(CASES, 5):
        row = shared["cases"][name]
        completed = name in ("fixed", "interactive", "resume")
        planned = name in ("interactive", "cancel", "resume", "changed", "shrink")
        outcome = "completed" if completed else "cancelled" if name == "cancel" else "failed"
        require(row["ok"] and row["outcome"] == outcome and row["ticks"] == ("3200" if completed else "0")
                and row["exitCode"] == (66 if outcome == "failed" else 0)
                and row["scheduled"] == (4 if planned else 0), name + " incorrect outcome")
        events = [dict(e, runId=str(number)) for e in exercise["sample"]["changes"]] if completed and planned else []
        require(row["changes"] == events, name + " incomplete event set")
        if not completed:
            require(row["traceSha256"] == row["signalSha256"] == EMPTY, name + " unexpected sample")
        elif planned:
            require(row["traceSha256"] == changed["traceSha256"] and
                    row["signalSha256"] == sha256(exercise["samples"].encode("ascii")).hexdigest(),
                    name + " different response")
    require(shared["cases"]["early"]["diagnostic"] == "New Fig5 commands require a confirmed pause" and
            shared["cases"]["cancelAppend"]["diagnostic"] == "Cannot add Fig5 commands while cancelling",
            "Причины отказа должны различаться")
    snapshots = {p["node"]: p["snapshot_sha256"] for p in exercise["platforms"]}
    require(set(data["platforms"]) == set(snapshots), "Нужны результаты пяти узлов")
    for node, platform in data["platforms"].items():
        result = reconstruct(shared, platform, snapshots[node], exercise["sample"])
        require(digest(result) == platform["report_sha256"], node + " report mismatch")
    return len(CASES) * len(data["platforms"])


class WorkerScheduleExercise(unittest.TestCase):
    def setUp(self):
        self.data = read("WorkerSchedule")
        self.runs = self.data["shared"]["cases"]

    def test_receipts(self):
        self.assertEqual(verify(self.data), 50)
        notes = (DOC / "WorkerSchedule.md").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(notes).hexdigest(), self.data["report_sha256_lf"])

    def test_did_not_apply_on_pause(self):
        self.runs["interactive"]["scheduledPause"]["applied"] = 4
        with self.assertRaisesRegex(ValueError, "premature"):
            verify(self.data)

    def test_no_terminal_changes_after_cancel(self):
        self.runs["cancel"]["changes"] = self.runs["interactive"]["changes"]
        with self.assertRaisesRegex(ValueError, "incomplete event set"):
            verify(self.data)

    def test_hidden_assignment(self):
        self.runs["resume"]["changes"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete event set"):
            verify(self.data)

    def test_same_commands_same_trace(self):
        self.runs["resume"]["traceSha256"] = self.runs["fixed"]["traceSha256"]
        with self.assertRaisesRegex(ValueError, "different response"):
            verify(self.data)

    def test_error_message(self):
        self.runs["changed"]["diagnostic"] = self.runs["shrink"]["diagnostic"]
        with self.assertRaisesRegex(ValueError, "report mismatch"):
            verify(self.data)


if __name__ == "__main__":
    unittest.main()
