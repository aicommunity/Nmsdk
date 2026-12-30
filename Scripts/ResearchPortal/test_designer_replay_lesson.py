"""Reconstruct in-process replay commands and archives from the independent experiment design."""
from uuid import UUID
import unittest

from test_worker_schedule_lesson import EMPTY, COLUMNS, digest, read, require
from test_designer_schedule_lesson import key

# One change at tick 123, column 4 of the independent fixed-run trace.
ALTERED = "e0d49d521c2c6be543a940adaf2eb65f6f040d9f7846f78a51e5f9044b623fd2"

DIFFERENCE = "CSNM.Output[2] at tick 123: expected -1.125, observed -1"
AUTHORS = ("window", "browser", "browser", "window")


def events(commands, sample, channel, rid, replay, browser, missed):
    """Use known submission positions and the native test's independently measured changes."""
    plan, writes, ids = [], [], set()
    order = [2, 4, 1, 3] if browser and not missed else [1, 2, 3, 4]
    require(len(commands) == len(sample) == 4, "Missing change, including the repeated assignment at 802")
    for pos, original in zip(order, sample):
        event = commands[pos-1]
        token = UUID(event["command"])
        owner = "browser" if browser else AUTHORS[pos-1]
        require(token not in ids and event == dict(command=str(token), actor=owner,
                tick=int(original["completedTicks"]), amplitude=original["accepted"]), "Submission order or actor")
        ids.add(token)
        identity = dict(actor="replay" if replay else owner, commandId=str(pos), channelId=channel, runId=rid)
        plan.append(dict(identity, target=original["target"], tick=original["completedTicks"],
                         value=original["accepted"]))
        writes.append(dict(original, **identity))
    if not replay:
        plan.sort(key=lambda c: int(c["commandId"]))
    return plan, writes


def archive(item, original, stimuli, sample, browser, engine, expected_trace, name, missed):
    """Rebuild the schedule, approval, journal, manifest, receipt and independent binding in order."""
    job = item["job"]
    meta = job["run"]
    origin = job["initial"]["source"]
    channel = key(origin["channel"])
    rid, instance = meta["runId"], meta["instanceId"]
    interactive = stimuli is not None
    replay = original is not None
    cancelled = name == "cancelled"
    diagnostic = DIFFERENCE if name == "different" else ""
    count = item["ticks"]
    require((808 <= count < 3200 if cancelled else count == 3200) and item["trace"] == expected_trace,
            "Unexpected extent or trace in " + name)
    inputs = item["inputs"]
    require(inputs["source"] == origin and origin["amplitude"] == 1 and not origin["dirty"] and
            inputs["reset"] is True and inputs["frequencyHz"] == 8000 and inputs["targetTicks"] == 3200 and
            inputs["channelIndex"] == 0 and [e["path"] for e in inputs["files"]] ==
            ["Model_00.xml", "Parameters_00.xml"] and
            job["initial"] == dict(experiment="project:variant:Fig5", source=origin, engineSha256=engine,
                                   snapshotSha256=digest(inputs)), "Wrong snapshot or executable")
    require(meta["projectId"] == key(origin["project"]) and meta["revision"] == key(origin["revision"]) and
            meta["execution"] == "application" and meta["mode"] == ("interactive" if interactive else "fixed") and
            meta["initiatedBy"] == ("window" if name.endswith("_window") else "browser") and
            instance == origin["id"] and job["changes"] == [] and job["changeCount"] == "0" and
            job["channels"] == [dict(channelId=channel, frequencyHz=8000, targetTicks="3200",
                                      controls=[sample[0]["target"]] if interactive else [])], "Wrong application input")
    plan, writes = events(stimuli, sample, channel, rid, replay, browser, missed) if interactive else ([], [])
    outcome = "cancelled" if cancelled else "completed"
    manifest = dict(version=1, instanceId=instance, runId=rid, channelId=channel, columns=COLUMNS,
                    encoding="binary64-le", timeUnit="s", potentialUnit="1", frequencyHz=8000, ticks=count,
                    bytes=count*72, traceSha256=expected_trace, requestSha256=digest(job))
    journal = dict(job, changes=writes, changeCount=str(len(writes)))
    if interactive or replay:
        require(item["plan"] == digest(plan), "Wrong chronological plan")
        manifest.update(version=2, scheduleSha256=digest(plan), journalSha256=digest(journal),
                        outcome=outcome, diagnosticSha256=EMPTY)
    if replay:
        first = original["job"]
        parent = first["run"]["runId"]
        require("replayOf" not in first["run"] and parent != rid and job == dict(first, run=dict(first["run"],
                runId=rid, initiatedBy=meta["initiatedBy"], replayOf=parent)), "Replay lost original conditions")
        approval = dict(version=1, instanceId=instance, runId=rid, replayOf=parent, requestSha256=digest(job),
                        originalReceiptSha256=original["receipt"], originalBindingSha256=original["binding"],
                        scheduleSha256=digest(plan))
        require(item["approval"] == digest(approval), "Unverified replay approval")
        manifest.update(version=3, matches=not (diagnostic or cancelled), firstDifference=diagnostic,
                        approvalSha256=digest(approval))
    else:
        require("replayOf" not in meta, "Expected a primary run")
    require(item["manifest"] == digest(manifest), "Wrong trace or comparison")
    receipt = dict(journal, result=dict(runId=rid, outcome=outcome, artifactSha256=digest(manifest),
                   channels=[dict(channelId=channel, completedTicks=str(count))]))
    binding = dict(version=1, runId=rid, receiptSha256=digest(receipt))
    if replay:
        binding.update(approvalSha256=digest(approval))
    else:
        binding.update(requestSha256=digest(job))
        if interactive:
            approved = dict(version=1, runId=rid, requestSha256=digest(job), schedule=plan,
                            commands=[c["command"] for c in stimuli])
            require(item["approved"] == digest(approved), "Wrong UUID binding")
            binding.update(approvedSha256=digest(approved))
    require(item["receipt"] == digest(receipt) and item["binding"] == digest(binding), "Wrong issued receipt")
    return writes


def group(proof, browser=None, missed=False, first=False):
    report, states, records = proof["report"], proof["states"], proof["records"]
    traces = read("WorkerSchedule")["shared"]["cases"]
    sample = read("TickJournal")["sample"]["changes"]
    batch = {"primary": None, "replay": "primary"} if browser else {
        "fixed": None, "fixed_window": "fixed", "fixed_browser": "fixed",
        "interactive": None, "interactive_window": "interactive", "interactive_browser": "interactive",
        "cancelled": "interactive", "pristine": None, "altered": None, "different": "altered"}
    require(set(records) == set(batch), "Expected all primary and replay archives")
    require(len({x["job"]["run"]["runId"] for x in records.values()}) ==
            len(records) - (0 if browser else 1), "Duplicate or missing ID")
    for name, parent in batch.items():
        rec = records[name]
        stimuli = report["primary"]["stimuli"] if browser else (
            report["interactive"]["primary"]["stimuli"] if name.startswith("interactive") or name == "cancelled"
            else None)
        engine = "gui" if browser or name in ("different", "altered", "pristine") else "driver"
        trace = traces["interactive" if stimuli else "fixed"]["traceSha256"]
        if name == "altered":
            trace = ALTERED
        if name == "cancelled":
            trace = report["cancelled"]["traceSha256"]
        changes = archive(rec, records.get(parent), stimuli, sample, browser, report[engine+"_sha256"], trace, name, missed)
        if parent and not browser:
            if name in ("cancelled", "different"):
                row = report[name] if name == "cancelled" else report["negative"][name]
            else:
                row = report[parent][name.split("_")[1]]
            require(row["changes"] == changes and row["runId"] == rec["job"]["run"]["runId"] and
                    row["replayOf"] == records[parent]["job"]["run"]["runId"] and
                    row["originalReceiptSha256"] == records[parent]["receipt"] and
                    row["receiptSha256"] == rec["receipt"] and row["artifactSha256"] == rec["manifest"] and
                    row["bindingSha256"] == rec["binding"] and row["approvalSha256"] == rec["approval"] and
                    row["traceSha256"] == rec["trace"] and row["ticks"] == rec["ticks"] and
                    row["phase"] == ("cancelled" if name == "cancelled" else "completed") and
                    row["comparison"] == ("unavailable" if name == "cancelled" else
                                          "different" if name == "different" else "match") and
                    row["diagnostic"] == (DIFFERENCE if name == "different" else "") and
                    row["firstDifference"] == (dict(tick=123, column=COLUMNS[4], reference=-1.125, actual=-1.)
                                               if name == "different" else None), "Wrong replay report " + name)

    if browser and missed:
        prefix, run, replay = report["beforeLeaving"], report["primary"], report["replay"]
        require(report["browser"] == browser and len(proof["captures"]) == 9 and
                prefix["runId"] == run["runId"] and prefix["control"] != run["control"] and
                prefix["phase"] == "paused" and prefix["stimuli"] == run["stimuli"][:2] and
                states["paused"]["stimuli"] == replay["stimuli"] == run["stimuli"] and
                replay["replayOf"] == run["runId"] and replay["originalReceiptSha256"] == run["receiptSha256"] and
                [c["body"]["action"] for c in report["commands"]] ==
                ["applicationStart", "applicationStimulate", "applicationStimulate", "applicationResume"] and
                all(c["status"] == 200 for c in report["commands"]), "Incomplete recovery after leaving the tab")
        terminal = {"primary": "primary", "replay": "replay"}
    elif browser:
        require(report["browser"] == browser and len(proof["captures"]) == 11 and
                report["rejected"]["error"] == "replay_read_only" and report["rejected"]["status"] == 409 and
                [c["status"] for c in report["commands"]] == [200]*6 + [503, 200] and
                [c["body"]["action"] for c in report["commands"]] ==
                ["applicationStart"] + ["applicationStimulate"]*4 + ["applicationResume", "applicationStart",
                                                                    "applicationResume"],
                "Unexpected duplicate or missing browser request")
        require(report["commands"][6]["body"]["command"] == states["paused"]["command"] and
                report["commands"][6]["body"]["originalReceiptSha256"] == records["primary"]["receipt"] and
                states["paused"]["stimuli"] == states["primary"]["stimuli"] == states["replay"]["stimuli"] and
                states["paused"]["runId"] == states["replay"]["runId"] and states["paused"]["ticks"] == 0 and
                states["paused"]["comparison"] == "pending" and states["replay"]["comparison"] == "match" and
                states["replay"]["applied"] == 4 and states["replay"]["ticks"] == 3200,
                "Browser acknowledgement recovery changed the experiment")
        terminal = {"primary": "primary", "replay": "replay"}
    else:
        require(len(proof["captures"]) == 9 and report["qt_checks"] == (247 if first else 249) and
                proof["fit"] == (0 if first else 2) and proof["copied"] == 2 and
                len(report["checks"]) == 23 and report["fixed"]["eviction"] ==
                dict(refusals=128, action="applicationCancel", command=states["22"]["command"],
                     error="command_conflict"), "Missing native control checks")
        neg = report["negative"]
        require({r["case"]: r["error"] for r in neg["refusals"]} == dict(wrongReceipt="replay_changed",
                wrongMode="replay_changed", damagedArchive="replay_unavailable",
                replayOfReplay="replay_unavailable", changedAmplitude="replay_changed") and
                records["pristine"]["job"] == records["altered"]["job"] and
                neg["originalReceiptSha256"] == records["pristine"]["receipt"] and
                neg["alteredReceiptSha256"] == records["altered"]["receipt"], "Wrong negative control")
        for n, mode in ((21, "fixed"), (25, "interactive")):
            primary, ready, window, client = [states[str(n+i)] for i in range(4)]
            require(primary["receiptSha256"] == report[mode]["receiptSha256"] and
                    ready["phase"] == "paused" and ready["ticks"] == 0 and ready["comparison"] == "pending" and
                    ready["runId"] == window["runId"] and ready["actor"] == client["actor"] == "window" and
                    window["actor"] == "browser" and client["source"]["command"] == report[mode]["recoveredCommand"]
                    and client["control"] != window["control"], "Wrong cross-client transition")
            for row in [window, ready, client]:
                require(primary.get("stimuli") == row.get("stimuli") and
                        row["originalReceiptSha256"] == primary["receiptSha256"] and
                        row["replayOf"] == primary["runId"] and
                        row["source"]["revision"] != primary["source"]["revision"] and
                        all(row["source"][k] == primary["source"][k] for k in
                            ("project", "channel", "id", "pid", "amplitude", "modelSha256")),
                        "Live address was stale or replay lost original commands")
        require(states["29-partial"]["ticks"] == states["29"]["ticks"] == report["cancelled"]["ticks"] and
                states["29"]["comparison"] == "unavailable" and "receiptSha256" not in states["29"] and
                states["29-partial"]["phase"] == "paused" and states["29"]["phase"] == "cancelled",
                "A cancelled prefix became a completed result")
        terminal = {"21": "fixed", "23": "fixed_window", "24": "fixed_browser", "25": "interactive",
                    "27": "interactive_window", "28": "interactive_browser"}
    for index, name in terminal.items():
        state, item = states[index], records[name]
        require(state["receiptSha256"] == item["receipt"] and state["artifactSha256"] == item["manifest"] and
                state["runId"] == item["job"]["run"]["runId"] and state["phase"] == "completed" and
                state["ticks"] == 3200 and (not batch[name] or state["comparison"] == "match"),
                "Client and archive disagree")
    return len(batch)



def verify(data):
    require(data["stage"] == "07.03" and data["stage_status"] == "running",
            "Designer is a partial milestone")
    require(set(data["builds"]) == {"arpl01", "arpl02", "arpl03"} and
            data["revision"] == data["builds"]["arpl03"]["revision"] and
            data["technical"]["first_full"]["passed"] == 110 and
            data["technical"]["first_full"]["total"] == 112, "Missing build and failure history")
    required = {p["node"] for p in read("TickJournal")["platforms"]}
    require(set(data["platforms"]) == required, "Expected observations from all platforms")
    total = 0
    for node, entry in data["platforms"].items():
        require(entry["layout"] == "corrected" and entry["package"] == "arpl03", "Outdated build")
        clients = entry["clients"]
        if node == "local":
            require(set(clients) == {"http", "chromium", "firefox", "return_chromium", "return_firefox"},
                    "Browser results missing")
        else:
            require(set(clients) == {"http"}, "Unexpected remote browser")
        for label, proof in clients.items():
            first = entry["layout"] == "initial"
            report = proof["report"]
            require(report["gui_sha256"] == entry["binaries"]["NeuroModeler"] and
                    (label != "http" or report["driver_sha256"] == entry["binaries"]["GuiLayoutAudit"]),
                    "The program does not match the capture")
            total += group(proof, None if label == "http" else label.split("_")[-1],
                           label.startswith("return_"), first)
        require(entry["checksum"] == digest({k: v for k, v in entry.items() if k != "checksum"}),
                node + " changed observations")
    return total


class DesignerReplay(unittest.TestCase):
    def setUp(self):
        self.data = read("DesignerReplay")
        self.site = self.data["platforms"]["local"]
        self.clients = self.site["clients"]
        self.http = self.clients["http"]
        self.report = self.http["report"]
        self.records = self.http["records"]

    def reject(self):
        self.site.pop("checksum")
        self.site["checksum"] = digest(self.site)
        with self.assertRaises(ValueError):
            verify(self.data)

    def test_exact(self):
        self.assertEqual(verify(self.data), 58)

    def test_missing_last_command(self):
        self.report["interactive"]["primary"]["stimuli"].pop()
        self.reject()

    def test_cancelled_verdict(self):
        self.report["cancelled"]["comparison"] = "match"
        self.reject()

    def test_pending_boundary(self):
        self.http["states"]["29-partial"]["ticks"] -= 1
        self.reject()

    def test_wrong_actor(self):
        self.report["interactive"]["window"]["changes"][0]["actor"] = "window"
        self.reject()

    def test_altered_reference(self):
        self.records["altered"]["trace"] = self.records["pristine"]["trace"]
        self.reject()

    def test_shifted_difference(self):
        self.report["negative"]["different"]["firstDifference"]["tick"] += 1
        self.reject()

    def test_hidden_unavailable(self):
        self.report["negative"]["refusals"].pop()
        self.reject()

    def test_expired_uuid(self):
        self.report["fixed"]["eviction"]["refusals"] -= 1
        self.reject()

    def test_trial_id(self):
        self.records["fixed_window"]["job"]["run"]["replayOf"] = self.report["fixed"]["window"]["runId"]
        self.reject()

    def test_link_to_manifest(self):
        self.http["states"]["22"]["originalReceiptSha256"] = self.records["fixed"]["manifest"]
        self.reject()

    def test_old_revision(self):
        state = self.http["states"]
        state["26"]["source"]["revision"] = state["25"]["source"]["revision"]
        self.reject()

    def test_reordered_plan(self):
        self.clients["chromium"]["report"]["primary"]["stimuli"].reverse()
        self.reject()

    def test_double_submission(self):
        writes = self.clients["firefox"]["report"]["commands"]
        writes.append(writes[-2])
        self.reject()

    def test_missing_prefix(self):
        self.clients["return_chromium"]["report"]["beforeLeaving"]["stimuli"].pop()
        self.reject()

    def test_lost_replay(self):
        self.clients["return_firefox"]["states"]["replay"]["comparison"] = "pending"
        self.reject()


if __name__ == "__main__":
    unittest.main()
