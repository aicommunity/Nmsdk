"""Audit the four Fig5 execution combinations using the archived Designer receipts."""
from hashlib import sha256
from uuid import UUID
import unittest

from test_worker_schedule_lesson import EMPTY, COLUMNS, digest, read, require
from test_schedule_delivery_lesson import completed


def key(value):
    binary = UUID(value).bytes
    return str(int.from_bytes(sha256(binary).digest()[:8], "big") or 1)


def archive(result, test, driver, sample, trace, done):
    job, inputs = test["request"], test["inputs"]
    origin, meta = inputs["source"], job["run"]
    run_id = result["runId"]
    channel = key(origin["channel"])
    initiator, actor = ("window", "browser") if done else ("browser", "window")
    require(origin["dirty"] is (not done) and origin["amplitude"] == (1 if done else .5) and
            inputs["generator"] == dict(amplitude=origin["amplitude"], delaySeconds=.1,
                                        frequencyHz=5, pulseSeconds=.001) and
            inputs["reset"] is True and inputs["channelIndex"] == inputs["startTimeSeconds"] == 0 and
            inputs["targetTicks"] == 3200 and inputs["frequencyHz"] == 8000 and
            [x["path"] for x in inputs["files"]] == ["Model_00.xml", "Parameters_00.xml"],
            "Unexpected initial model")
    require(meta["projectId"] == key(origin["project"]) and meta["revision"] == key(origin["revision"]) and
            meta["instanceId"] == origin["id"] and meta["runId"] == run_id and
            meta["mode"] == "interactive" and meta["execution"] == "application" and
            meta["initiatedBy"] == result["initiatedBy"] == initiator and result["actor"] == actor and
            job["changes"] == [] and job["changeCount"] == "0" and "result" not in job and
            job["channels"] == [dict(channelId=channel, frequencyHz=8000, targetTicks="3200",
                                      controls=[sample[0]["target"]])] and
            job["initial"] == dict(experiment="project:variant:Fig5", engineSha256=driver,
                                   snapshotSha256=digest(inputs), source=origin), "Wrong input binding")
    plan, changes = [], []
    actors = ("window", "browser", "browser", "window") if done else ("browser",)
    require(result["scheduled"] == len(result["stimuli"]) == len(actors), "Incomplete schedule")
    seen = {UUID(origin["command"])}
    for number, (author, event) in enumerate(zip(actors, result["stimuli"]), 1):
        template = sample[number-1]
        token = UUID(event["command"])
        require(token not in seen and event == dict(actor=author, command=str(token),
                tick=int(template["completedTicks"]), amplitude=template["accepted"]), "Wrong stimulus")
        seen.add(token)
        identity = dict(actor=author, commandId=str(number), runId=run_id, channelId=channel)
        plan.append(dict(identity, target=template["target"], tick=template["completedTicks"],
                         value=template["accepted"]))
        if done:
            changes.append(dict(template, **identity))
    ticks, outcome = (3200, "completed") if done else (0, "cancelled")
    require(result["changes"] == changes and result["applied"] == len(changes) and
            result["outcome"] == outcome and result["ticks"] == str(ticks), "Wrong applied journal")
    for field in ("traceSha256", "signalSha256"):
        require(result[field] == (trace[field] if done else EMPTY), "Different samples")
    journal = dict(job, changes=changes, changeCount=str(len(changes)))
    manifest = dict(version=2, runId=run_id, instanceId=origin["id"], channelId=channel,
                    columns=COLUMNS, encoding="binary64-le", timeUnit="s", potentialUnit="1",
                    frequencyHz=8000, ticks=ticks, bytes=ticks*72, traceSha256=result["traceSha256"],
                    requestSha256=digest(job), scheduleSha256=digest(plan), journalSha256=digest(journal),
                    diagnosticSha256=EMPTY, outcome=outcome)
    receipt = dict(journal, result=dict(runId=run_id, outcome=outcome, artifactSha256=digest(manifest),
                                      channels=[dict(channelId=channel, completedTicks=str(ticks))]))
    require(digest(manifest) == result["artifactSha256"] and digest(receipt) == result["receiptSha256"],
            "Rebuilt manifest or receipt differs")
    return origin


def client_result(proof, machine, sample, trace, browser):
    report = proof["report"]
    require(report["driver_sha256"] == machine["GuiLayoutAudit"] and
            report["gui_sha256"] == machine["NeuroModeler"] and report["status"] == "passed" and
            report["browser"] == browser and ("lost stimulus reply" in report["checks"]) == bool(browser) and
            len(proof["captures"]) == (25 if browser else 6), "Missing client record")
    a, b = [archive(report[k], proof[k], machine["GuiLayoutAudit"], sample, trace, k == "completed")
            for k in ("completed", "cancelled")]
    require(all(a[k] == b[k] for k in ("id", "pid", "project", "channel")) and
            all(a[k] != b[k] for k in ("revision", "modelSha256", "command")), "Wrong second project")
    states = proof["states"]
    require(len(states) == len({row["control"] for row in states}) == 6, "Stale controls")
    for n, state in enumerate(states):
        final = report["completed" if n < 4 else "cancelled"]
        count = (0, 1, 4, 4, 1, 1)[n]
        phase = ("paused", "paused", "paused", "completed", "paused", "cancelled")[n]
        require(state["phase"] == phase and state["runId"] == final["runId"] and
                state["actor"] == ("browser" if n in (3, 4) else "window") and
                (state["ticks"], state["applied"]) == ((3200, 4) if n == 3 else (0, 0)) and
                state["stimuli_sha256"] == digest(final["stimuli"][:count]), "Invalid Qt observation")
        if n in (0, 1, 2, 4):
            expected = final["stimuli"][count-1]["command"] if count else a["command"]
            require(state["command"] == expected, "Wrong last command")
        else:
            require(state["command"] not in [s["command"] for s in final["stimuli"]],
                    "Completion or cancellation reported a stimulus")
    return report["completed"]["runId"], report["cancelled"]["runId"]


def verify(data):
    worker = read("WorkerSchedule")
    fixed = read("Integration")["observed"]["full_trace_sha256"]
    baseline = read("ScheduleDelivery")["platforms"]
    sample = read("TickJournal")["sample"]["changes"]
    trace = worker["shared"]["cases"]["interactive"]
    first = worker["shared"]["firstChangeFromFixed"]
    require(set(data["platforms"]) == set(baseline) and data["checks"] == ["07.02"] and
            data["status"] == "passed", "Missing site or wrong verification")
    ids = set()
    for node, entry in data["platforms"].items():
        machine, steps = entry["binaries"], entry["steps"]
        live = entry["fixed"]
        require(live["status"] == "passed" and live["driver_sha256"] == machine["GuiLayoutAudit"] and
                live["gui_sha256"] == machine["NeuroModeler"] and live["exit"]["ticks"] == 0 and
                live["exit"]["sha256"] == EMPTY and 0 < live["cancelled"]["ticks"] < 3200,
                "Invalid fixed run")
        for name, value in fixed.items():
            require(steps[name]["sha256"] == live[name]["sha256"] == value and
                    steps[name]["ticks"] == live[name]["ticks"] == 3200 and
                    steps[name]["responses_sha256"] == live[name]["responses_sha256"] and
                    steps[name]["amplitude"] == live[name]["amplitude"] == (1 if name == "original" else .5),
                    "Fixed data differ from integration test")
        require(steps["prior_events_intact"] and steps["checks"] >= 145 and
                entry["guards"] == ["external edit was not rolled back",
                                    "restore generator after concurrent gain edit",
                                    "keep independent gain edit", "reset test gain after independent edit"],
                "Unverified restoration after an external edit")
        interactive = steps["interactive"]
        require(interactive["sha256"] == trace["traceSha256"] and interactive["ticks"] == 3200 and
                interactive["first_difference_from_fixed"] == dict(tick=first["tick"],
                    column=COLUMNS.index(first["column"]), expected=first["reference"], observed=first["actual"]),
                "Incorrect first divergence from the original")
        queue = entry["queue"]
        require(queue["driver_sha256"] == machine["GuiLayoutAudit"] and queue["cancelled_ticks"] == 0 and
                queue["commands"] == 8 and queue["runs"] == 2, "Unverified background run")
        completed(queue, True, sample, trace)
        require(set(entry["clients"]) == ({"http", "chromium", "firefox"} if node == "local" else {"http"}),
                "Missing live test")
        for label, proof in entry["clients"].items():
            for run in client_result(proof, machine, sample, trace, None if label == "http" else label):
                require(run not in ids, "Reused result")
                ids.add(run)
        require(entry["checksum"] == digest({k: v for k, v in entry.items() if k != "checksum"}),
                node + " inconsistent observations")
    return len(ids)


class DesignerScheduleExercise(unittest.TestCase):
    def setUp(self):
        self.data = read("DesignerSchedule")
        self.platform = self.data["platforms"]["local"]
        self.proof = self.platform["clients"]["http"]
        self.row = self.proof["report"]["completed"]

    def rejected(self):
        # Refresh the outer digest to exercise the content checks.
        self.platform.pop("checksum")
        self.platform["checksum"] = digest(self.platform)
        with self.assertRaises(ValueError):
            verify(self.data)

    def test_runs(self):
        self.assertEqual(verify(self.data), 14)

    def test_same_samples_missing_assignment(self):
        self.row["changes"].pop()
        self.row["applied"] = 3
        self.rejected()

    def test_actor(self):
        self.row["stimuli"][1]["actor"] = self.row["changes"][1]["actor"] = "window"
        self.rejected()

    def test_same_tick(self):
        self.row["changes"][:2] = self.row["changes"][1::-1]
        self.rejected()

    def test_wrong_channel_everywhere(self):
        for event in self.row["changes"]:
            event["channelId"] = "1"
        self.proof["completed"]["request"]["channels"][0]["channelId"] = "1"
        self.rejected()

    def test_pending_at_cancel(self):
        self.proof["report"]["cancelled"]["applied"] = 1
        self.rejected()

    def test_duplicate_command(self):
        self.row["stimuli"][3]["command"] = self.row["stimuli"][2]["command"]
        self.rejected()

    def test_edit_lost(self):
        self.platform["guards"].remove("keep independent gain edit")
        self.rejected()

    def test_snapshot(self):
        self.proof["completed"]["inputs"]["files"][0]["bytes"] -= 1
        self.rejected()

    def test_stale_last_command(self):
        self.proof["states"][2]["command"] = self.row["stimuli"][2]["command"]
        self.rejected()


if __name__ == "__main__":
    unittest.main()
