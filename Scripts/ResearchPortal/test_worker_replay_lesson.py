"""Rebuild both primary requests, approvals, schedules, manifests and replay receipts."""
from copy import deepcopy
import unittest

from test_worker_schedule_lesson import EMPTY, COLUMNS, digest, read, require
from test_designer_schedule_lesson import client_result

# Recorded separately after changing exactly one binary64 sample at tick 123.
ALTERED = "ef2c925517646f4dd8b8b36889858a8146ea31ca4176ee9f4945d83a303bcca6"
CASES = ("fixedReplay", "interactiveReplay", "duplicate", "missing802", "fixedWithSchedule",
         "noSchedule", "wrongRequest", "wrongReceipt", "missingSnapshot", "changedSignal")


def manifest(job, journal, trace, schedule=None, approval=None, diagnostic=""):
    run = job["run"]
    result = dict(version=1, instanceId=run["instanceId"], runId=run["runId"], channelId="1",
                  columns=COLUMNS, encoding="binary64-le", timeUnit="s", potentialUnit="1",
                  frequencyHz=8000, ticks=3200, bytes=230400, traceSha256=trace, requestSha256=digest(job))
    if schedule is not None:
        result.update(version=2, scheduleSha256=digest(schedule), journalSha256=digest(journal),
                      diagnosticSha256=EMPTY, outcome="completed")
    if approval:
        result.update(version=3, approvalSha256=digest(approval), matches=not diagnostic, firstDifference=diagnostic)
    return result


def receipt(journal, metadata):
    return dict(journal, result=dict(runId=journal["run"]["runId"], outcome="completed",
                channels=[dict(channelId="1", completedTicks="3200")], artifactSha256=digest(metadata)))


def verify_worker(report, approved, fixture, snapshot, engine):
    require(report["ok"] and report["firstDifference"] is None and report["engineSha256"] == engine
            and report["originalsUnchanged"] is True,
            "Incomplete worker test or changed engine")
    cases = report["cases"]
    require(set(cases) == {"fixed", "interactive", *CASES}, "Missing positive or negative control")
    plans = {}
    for number, name in enumerate(("fixed", "interactive"), 5):
        original = cases[name]
        interactive = name == "interactive"
        ref = approved[name]
        job = deepcopy(fixture)
        job.update(changes=[], changeCount="0")
        job["run"].update(runId=str(number), mode=name, execution="background", initiatedBy="browser")
        job["initial"].update(engineSha256=engine, snapshotSha256=snapshot)
        if not interactive:
            job["initial"]["publication"] = "neuron:publication:2022"
            job["channels"][0]["controls"] = []
        events = fixture["changes"] if interactive else []
        schedule = [dict(commandId=e["commandId"], actor=e["actor"], target=e["target"], runId=str(number),
                         channelId="1", tick=e["completedTicks"], value=e["accepted"]) for e in events]
        journal = dict(job, changes=events, changeCount=str(len(events)))
        meta = manifest(job, journal, ref["traceSha256"], schedule if interactive else None)
        require(original["ok"] and original["exitCode"] == 0 and original["artifactSha256"] == digest(meta)
                and all(original[k] == ref[k] for k in ("outcome", "ticks", "scheduled", "traceSha256",
                                                        "signalSha256", "changes")), "Invalid primary archive")
        plans[number] = job, schedule, journal, meta, ref
    for name, run_id, key in zip(CASES, (11, 12, 12, 13, 14, 15, 16, 17, 18, 19), (5, 6, 6, 6, 5, 6, 5, 6, 5, 6)):
        job, schedule, journal, meta, ref = plans[key]
        row = cases[name]
        control = name == "changedSignal"
        if control:
            meta = dict(meta, traceSha256=ALTERED)
        address = dict(runId=str(run_id), replayOf=str(key), instanceId=str(run_id + 100),
                       initiatedBy="browser" if run_id == 12 else "window")
        proof = dict(address, version=1, requestSha256=digest(job), receiptSha256=digest(receipt(journal, meta)))
        if key == 6 and name != "noSchedule":
            proof["schedule"] = schedule[:-1] if name == "missing802" else schedule
        if name == "fixedWithSchedule":
            proof["schedule"] = []
        if name == "wrongRequest":
            proof["requestSha256"] = "0"*64
        if name == "wrongReceipt":
            proof["receiptSha256"] = "0"*64
        exit_code = 67 if control else 0 if name in ("fixedReplay", "interactiveReplay") else 64
        require(row["ok"] and row["runId"] == str(run_id) and row["replayOf"] == str(key) and
                row["exitCode"] == exit_code and row["approvalSha256"] == digest(proof),
                name + " invalid replay authorization or outcome")
        if exit_code == 64:
            fields = {"ok", "runId", "replayOf", "approvalSha256", "exitCode"}
            if name == "missing802":
                fields.add("diagnostic")
                require(row["diagnostic"] == "PGenerator.Amplitude at tick 802, commandId=93: approval and archive differ",
                        "No location for the omitted assignment")
            require(set(row) == fields, "Rejected replay reported a result")
            continue
        replay = dict(job, run=dict(job["run"], **address))
        identity = dict(actor="replay", runId=str(run_id))
        plan = [dict(event, **identity) for event in schedule]
        rows = [dict(event, **identity) for event in journal["changes"]]
        actual = dict(replay, changes=rows, changeCount=str(len(rows)))
        first = dict(tick=123, column=COLUMNS[4], reference=-1.125, actual=-1.) if control else None
        text = "CSNM.Output[2] at tick 123: expected -1.125, observed -1" if control else ""
        metadata = manifest(replay, actual, ref["traceSha256"], plan, proof, text)
        issued = digest(receipt(actual, metadata))
        require(row["bindingSha256"] == digest(dict(version=1, runId=str(run_id),
                approvalSha256=digest(proof), receiptSha256=issued)), "Replay binding changed")
        require(row["changes"] == rows and row["ticks"] == 3200 and row["matches"] is (not control)
                and row["firstDifference"] == first and row["diagnostic"] == text and
                row["traceSha256"] == ref["traceSha256"] and row["signalSha256"] == ref["signalSha256"] and
                row["scheduleSha256"] == digest(plan) and row["artifactSha256"] == digest(metadata) and
                row["receiptSha256"] == issued, name + " inconsistent comparison")


def verify(data):
    require(data["stage"] == "07.03" and data["stage_status"] == "running" and
            data["technical"]["final"]["passed"] == 108 and data["technical"]["final"]["total"] == 109 and
            data["technical"]["isolated_reopen"]["repetitions"] == 3 and
            data["technical"]["isolated_reopen"]["passed"] == 1,
            "Expected a verified console milestone, not a completed stage")
    primary = read("WorkerSchedule")["shared"]["cases"]
    fixture = read("TickJournal")
    snapshots = {p["node"]: p["snapshot_sha256"] for p in fixture["platforms"]}
    require(set(data["platforms"]) == set(snapshots), "Expected all five sites")
    for node, entry in data["platforms"].items():
        machine = entry["binaries"]
        verify_worker(entry["worker"], primary, fixture["sample"], snapshots[node], machine["NeuroModelerConsole"])
        baseline = read("Integration")["observed"]["full_trace_sha256"]
        require(all(entry["fixed_application"][label] == value for label, value in baseline.items()),
                "Fixed Designer comparison changed")
        require(set(entry["clients"]) == ({"http", "chromium", "firefox"} if node == "local" else {"http"}),
                "Missing application client")
        for label, proof in entry["clients"].items():
            client_result(proof, machine, fixture["sample"]["changes"], primary["interactive"],
                          None if label == "http" else label)
            rejected = proof["report"]["rejected"]
            require(rejected["phase"] == "failed" and rejected["error"] == "storage_failed" and
                    rejected["ticks"] == rejected["applied"] == 0 and not rejected["stimuli"] and
                    rejected["artifactSha256"] == "" and rejected["runId"] not in
                    [proof["report"][key]["runId"] for key in ("completed", "cancelled")],
                    "An unapproved command produced an archive or sample")
            for key in ("completed", "cancelled"):
                row = proof["report"][key]
                rid = row["runId"]
                job = proof[key]["request"]
                plan = [dict(commandId=str(n), actor=s["actor"], target=fixture["sample"]["changes"][0]["target"],
                             runId=rid, channelId=job["channels"][0]["channelId"], tick=str(s["tick"]),
                             value=s["amplitude"]) for n, s in enumerate(row["stimuli"], 1)]
                approval = dict(version=1, runId=rid, requestSha256=digest(job), schedule=plan,
                                commands=[s["command"] for s in row["stimuli"]])
                require(proof[key]["approved_sha256"] == digest(approval) and
                        proof[key]["binding_sha256"] == digest(dict(version=1, runId=rid,
                        requestSha256=digest(job), receiptSha256=row["receiptSha256"],
                        approvedSha256=digest(approval))), "Archive does not match the acknowledged schedule")
        require(entry["checksum"] == digest({k: v for k, v in entry.items() if k != "checksum"}),
                node + " changed observations")
    return len(snapshots)*12


class ReplayExercise(unittest.TestCase):
    def setUp(self):
        self.data = read("WorkerReplay")
        self.site = self.data["platforms"]["local"]
        self.cases = self.site["worker"]["cases"]
        self.replay = self.cases["interactiveReplay"]

    def reject(self):
        self.site.pop("checksum")
        self.site["checksum"] = digest(self.site)
        with self.assertRaises(ValueError):
            verify(self.data)

    def test_receipts(self):
        self.assertEqual(verify(self.data), 60)

    def test_coincident_samples(self):
        self.replay["changes"].pop()
        self.reject()

    def test_disguised_origin(self):
        self.replay["changes"][0]["actor"] = "window"
        self.reject()

    def test_same_id(self):
        self.replay["runId"] = self.replay["replayOf"]
        self.reject()

    def test_missing_event_diagnostic(self):
        self.cases["missing802"]["diagnostic"] = "invalid schedule"
        self.reject()

    def test_substitute_result(self):
        self.cases["changedSignal"]["matches"] = True
        self.cases["changedSignal"]["firstDifference"] = None
        self.reject()

    def test_signal_selection(self):
        self.cases["changedSignal"]["firstDifference"]["column"] = COLUMNS[3]
        self.reject()

    def test_lost_approval(self):
        self.site["clients"]["http"]["report"]["rejected"]["ticks"] = 1
        self.reject()

    def test_binding(self):
        self.replay["bindingSha256"] = self.replay["receiptSha256"]
        self.reject()

    def test_different_approved_commands(self):
        self.site["clients"]["firefox"]["completed"]["approved_sha256"] = EMPTY
        self.reject()

    def test_reopened_primary(self):
        self.cases["missingSnapshot"]["exitCode"] = 0
        self.reject()


if __name__ == "__main__":
    unittest.main()
