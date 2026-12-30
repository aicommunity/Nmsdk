"""Independently reconstruct Fig5 queue receipts from the original client actions."""
from hashlib import sha256
import unittest

from test_worker_schedule_lesson import EMPTY, DOC, digest, read, require
from test_worker_replay_lesson import manifest

DIFFERENCE = "CSNM.Output[2] at tick 123: expected -1.125, observed -1"
PILOT = [(800, .25), (800, .75), (801, .5), (802, .5)]
CASES = {"fixed": (0, "completed"), "interactive": (0, "completed"), "cancel": (0, "cancelled"),
         "injected": (66, "failed"), "foreignReceipt": (65, "refused"), "foreignBinding": (65, "refused")}


def reconstruct(key, records, sources, sample, engine, expected):
    row = records[key]
    job = row["job"]
    run = job["run"]
    origin = run["initiatedBy"]
    parent = run.get("replayOf")
    channel, = job["channels"]
    number = channel["channelId"]
    interactive = run["mode"] == "interactive"
    require(key == run["runId"] and run["execution"] == "background" and
            job["initial"]["engineSha256"] == engine and not job["changes"] and job["changeCount"] == "0" and
            channel["targetTicks"] == "3200" and channel["frequencyHz"] == 8000, "Wrong job")
    require(channel["controls"] == ([sample[0]["target"]] if interactive else []), "Unexpected controls")
    require(run["mode"] in ("interactive", "fixed"), "Unknown mode")
    require(origin in ("window", "browser") and (parent or origin == "browser"), "Wrong initiating client")
    if parent:
        original = records[parent]
        previous = original["job"]
        require(original["outcome"] == "completed" and "replayOf" not in previous["run"] and
                run["instanceId"] != previous["run"]["instanceId"] and
                job == dict(previous, run=dict(previous["run"], instanceId=run["instanceId"], runId=key,
                                               replayOf=parent, initiatedBy=origin)), "Replay changed original settings")
    actor = "replay" if parent else "browser"
    inputs = []
    changes = []
    if interactive:
        commands = sources[parent or key]
        require([(v["tick"], v["amplitude"]) for v in commands] == PILOT and
                len({v["command"] for v in commands}) == 4 and
                all(v["action"] == "stimulate" and v["id"] == (parent or key) for v in commands),
                "Missing or reordered assignment")
        for i, event in enumerate(sample, 1):
            t, amp = PILOT[i-1]
            require((str(t), amp) == (event["completedTicks"], event["accepted"]), "Pilot drift")
            identity = dict(actor=actor, runId=key, channelId=number, commandId=str(i))
            inputs.append(dict(identity, target=event["target"], tick=str(t), value=amp))
            changes.append(dict(event, **identity))
    approval = None
    if parent:
        approval = dict(version=2, runId=key, replayOf=parent, instanceId=run["instanceId"], initiatedBy=origin,
                        requestSha256=digest(previous), receiptSha256=original["receipt"])
        if interactive:
            approval["schedule"] = [dict(v, actor="browser", runId=parent) for v in inputs]
        require(row["approval"] == digest(approval), "Unexpected approval")
        if "submission" in row:
            submitted = row["submission"]
            require(submitted["action"] == "replay" and submitted["replayOf"] == parent and
                    submitted["originalReceiptSha256"] == original["receipt"], "Wrong receipt requested")
    if expected == "orphan":
        require(row["state"] == "failed" and row["control"]["action"] == "cancel" and
                row["control"]["requestSha256"] == digest(job) and row["progress"]["state"] == "paused" and
                row["progress"]["ticks"] == 0 and not {"outcome", "binding", "receipt", "trace"}.intersection(row),
                "Orphan credited or never cancelled")
        return
    cancelled = expected == EMPTY
    outcome = "cancelled" if cancelled else "completed"
    require(row["trace"] == expected and row["outcome"] == outcome, "Wrong trace or outcome")
    applied = [] if cancelled else changes
    require(row["changes"] == applied, "Incorrect event journal")
    journal = dict(job, changes=applied, changeCount=str(len(applied)))
    different = bool(parent and not cancelled and original["trace"] != expected)
    diagnostic = DIFFERENCE if different else ""
    payload = manifest(job, journal, expected, inputs if interactive or parent else None, approval, diagnostic)
    payload["channelId"] = number
    if cancelled:
        payload.update(bytes=0, ticks=0, matches=False, outcome=outcome)
    if interactive or parent:
        require(digest(inputs) == row["schedule"], "Schedule changed")
    result = dict(runId=key, artifactSha256=digest(payload), outcome=outcome,
                  channels=[dict(channelId=number, completedTicks=str(payload["ticks"]))])
    require(result["artifactSha256"] == row["manifest"], "Incorrect manifest")
    require(digest(dict(journal, result=result)) == row["receipt"], "Incorrect receipt")
    if parent:
        require(row["comparison"] == diagnostic, "First divergence")
        ref = dict(version=1, runId=key, approvalSha256=digest(approval), receiptSha256=row["receipt"])
        require(digest(ref) == row["binding"], "Unbound replay")


def geometry(client):
    measurements = client["report"]["geometry"]
    require([g["step"] for g in measurements] == list(map(str, range(21, 28))), "Missing Qt frame")
    for g in measurements:
        require(g["fits"] and not g["errors"] and g["wholeRows"] > 0 and
                g["wholeRows"] == sum(0 <= r["y"] and r["y"] + r["height"] <= g["viewportHeight"]
                                      for r in g["rows"]), "No complete table row")
        require(len(g["headers"]) == 5 and all(h["fits"] and h["x"] >= 0 and
                h["width"] >= h["required"] > 0 and h["x"] + h["width"] <= g["viewportWidth"]
                for h in g["headers"]), "Truncated table header")
        for r in g["rows"]:
            for name in ("origin", "status", "ticks"):
                box = r[name]
                require(box["fits"] and box["width"] >= box["required"] >= box["advance"] > 0 and
                        r["height"] >= box["requiredHeight"], "Truncated status or initiator")
        for name in ("description", "details"):
            box = g[name]
            if not box["visible"]:
                require(name == "description" and g["step"] in ("21", "22"), "Hidden run details")
                continue
            require(box["fits"] and box["availableHeight"] >= box["textHeight"] and
                    box["availableWidth"] >= box["textWidth"] and box["height"] >= box["heightForWidth"],
                    "Truncated description")
        d = g["details"]
        require(d["height"] <= d["viewport"]["height"] + d["viewport"]["maximum"],
                "Run details cannot be reached")


def web_geometry(client):
    states = client["report"]["confirmations"]
    require([(r["width"], r["height"]) for r in states] ==
            [(320, 900), (320, 300), (320, 300), (320, 300), (320, 900), (390, 900), (1360, 900)],
            "Missing browser layout")
    for state, focus in zip(states, ("Paused", "Paused", "Commit", "Cancel", "Commit", "Commit", "Commit")):
        selected = "queueReplay" + focus
        require(state["focus"] == selected and selected in state["boxes"], "Keyboard focus lost")
        screen = state["visible"]
        for key, rect in state["boxes"].items():
            if state["height"] == 300 and key != selected:
                continue
            require(screen["left"] - 1 <= rect["left"] < rect["right"] <= screen["right"] + 1 and
                    screen["top"] - 1 <= rect["top"] < rect["bottom"] <= screen["bottom"] + 1,
                    "Clipped confirmation")


def client(label, bundle, entry, sample, traces):
    result, records = bundle["report"], bundle["records"]
    engine = entry["binaries"]["NeuroModelerConsole"]
    published, variant, interactive = traces
    expected = {}

    def add(key, trace, parent=None, actor="browser"):
        item = records[key]
        require(key not in expected, "Duplicate run")
        require(item["job"]["run"].get("replayOf") == parent and item["job"]["run"]["initiatedBy"] == actor,
                "Wrong parent or initiator")
        expected[key] = trace

    def listed(row, trace, parent=None):
        key = row["id"]
        add(key, trace, parent)
        rec = records[key]
        complete = trace not in (EMPTY, "orphan")
        state = "failed" if trace == "orphan" else "completed" if complete else "cancelled"
        require(row["state"] == rec["state"] == state and row["ticks"] == (3200 if complete else 0),
                "Outcome differs from queue")
        require(row.get("receiptSha256") == (rec["receipt"] if complete else None), "Unexpected public receipt")
        if parent:
            different = complete and trace != records[parent]["trace"]
            comparison = "unavailable" if not complete else "different" if different else "match"
            require(row["comparison"] == comparison and row["firstDifference"] == (DIFFERENCE if different else "")
                    and row["originalReceiptSha256"] == records[parent]["receipt"]
                    and row["replayOf"] == parent, "Wrong first difference or parent")
        return key

    require(result["status"] == "passed", "Missing client test")
    sources = {key: item["commands"] for key, item in records.items() if "commands" in item}
    if label == "http":
        require(result["engineSha256"] == engine, "Wrong worker")
        changed = "e0d49d521c2c6be543a940adaf2eb65f6f040d9f7846f78a51e5f9044b623fd2"
        for section, trace in (("designer", variant), ("fixed", published), ("interactive", interactive),
                               ("different", changed)):
            pair = result[section]
            key = listed(pair["primary"], trace)
            listed(pair["replay"], published if section == "different" else trace, key)
            if section == "designer":
                src = records[key]["job"]["initial"]["source"]
                require(src["dirty"] is True and src["amplitude"] == .5, "Lost unsaved amplitude")
        fixed = result["fixed"]["primary"]["id"]
        active = result["interactive"]
        require(active["paused"]["id"] == active["replay"]["id"] and
                active["paused"]["comparison"] == "pending" and active["paused"]["applied"] == 0 and
                active["paused"]["confirmed"] == active["paused"]["scheduled"] == 4, "Unconfirmed pause")
        listed(result["cancelBeforeStart"], EMPTY, active["primary"]["id"])
        listed(result["cancelPaused"], EMPTY, fixed)
        missing = result["missingSnapshot"]
        add(missing, published)
        require(records[missing]["state"] == "failed", "Missing primary accepted")
        held = result["orphan"]["held"]
        failed = listed(result["orphan"]["final"], "orphan", missing)
        require(held["id"] == failed and held["state"] == "disconnected" and
                held["comparison"] == "pending", "Lost unverified worker")
        listed(result["afterLoss"], published, fixed)
    elif label == "native":
        geometry(bundle)
        require(result["driver_sha256"] == entry["binaries"]["GuiLayoutAudit"] and
                result["gui_sha256"] == entry["binaries"]["NeuroModeler"] and bundle["qt_checks"] >= 140 and
                len(bundle["shots"]) == len(result["screenshots"]) == 7, "Wrong Qt coverage")
        main, paper = result["original"]["id"], result["paper"]["id"]
        src = records[main]["job"]["initial"]["source"]
        require(src["dirty"] is False and src["amplitude"] == 1, "Changed native snapshot")
        add(main, interactive)
        add(paper, published)
        add(result["interactive"], interactive, main, "window")
        add(result["fixed"], published, paper, "window")
        add(result["cancelled"], EMPTY, main)
        require({r["id"] for r in result["runs"]} == set(expected) and len(result["replays"]) == 3 and
                all(records[e["id"]]["submission"] == e["request"] for e in result["replays"].values()),
                "Native retry created duplicate or changed command")
    else:
        web_geometry(bundle)
        sequence = result["commands"]
        require(label == result["browser"] and len(sequence) == 13 and sequence[6] == sequence[7] and
                len({c["command"] for c in sequence}) == 12 and len(bundle["shots"]) == 12,
                "Browser did not reuse the command after lost reply")
        main = result["interactive"]["replayOf"]
        sources[main] = sequence[1:5]
        for mode, trace in (("interactive", interactive), ("fixed", published)):
            pair = result[mode]
            add(pair["replayOf"], trace)
            add(pair["id"], trace, pair["replayOf"])
            require(pair["traceSha256"] == trace and pair["comparison"] == "match" and
                    pair["receiptSha256"] == records[pair["id"]]["receipt"] and
                    pair["originalReceiptSha256"] == records[pair["replayOf"]]["receipt"] and
                    pair["matchesArchive"] == (mode == "fixed"), "Publication confused with primary")
        add(result["cancelled"], EMPTY, main)
        for i, key in ((6, main), (9, main), (12, result["fixed"]["replayOf"])):
            require(sequence[i]["replayOf"] == key and sequence[i]["paused"] == (i != 12) and
                    sequence[i]["originalReceiptSha256"] == records[key]["receipt"], "Wrong browser selection")
    require(set(expected) == set(records), "Unexpected jobs")
    for key, trace in expected.items():
        reconstruct(key, records, sources, sample, engine, trace)
    return list(records)


def verify(data):
    sample = read("TickJournal")["sample"]["changes"]
    fixed = read("Integration")["observed"]["full_trace_sha256"]
    pilot = read("WorkerSchedule")["shared"]["cases"]["interactive"]["traceSha256"]
    traces = fixed["original"], fixed["edited"], pilot
    ids = []
    sites = {p["node"] for p in read("TickJournal")["platforms"]}
    require(set(data["platforms"]) == sites, "Missing operating system or machine")
    for node, entry in data["platforms"].items():
        worker = entry["control"]
        require(worker["ok"] and worker["engineSha256"] == entry["binaries"]["NeuroModelerConsole"] and
                set(worker["cases"]) == set(CASES), "Wrong worker coverage")
        for key, (code, outcome) in CASES.items():
            case = worker["cases"][key]
            require(case["exitCode"] == code and case["ok"] and case["paused"]["state"] == "paused" and
                    case["paused"]["ticks"] == 0, "Wrong control result")
            if outcome == "completed":
                require(case["matches"] and case["traceSha256"] == (pilot if key == "interactive" else traces[0]),
                        "Unverified command-line replay")
            else:
                require(case["outcome"] == outcome and "receiptSha256" not in case, "Spurious replay credit")
            if key.startswith("foreign"):
                require(case["preserved"] == ("receipt.json" if key == "foreignReceipt" else "binding.json"),
                        "Replaced foreign file")
        clients = entry["clients"]
        require(set(clients) == ({"http", "native", "chromium", "firefox"} if node == "local" else {"http", "native"}),
                "Incorrect client coverage")
        for name, bundle in clients.items():
            ids.extend(client(name, bundle, entry, sample, traces))
        require(digest({k: v for k, v in entry.items() if k != "checksum"}) == entry["checksum"],
                "Changed client evidence")
    require(len(set(ids)) == len(ids), "Non-unique run")
    return len(ids)


class QueueReplayLesson(unittest.TestCase):
    def setUp(self):
        self.data = read("QueueReplay")
        self.site = self.data["platforms"]["local"]
        self.http = self.site["clients"]["http"]
        self.web = self.site["clients"]["firefox"]
        self.native = self.site["clients"]["native"]
        self.records = self.http["records"]
        self.primary = self.records[self.http["report"]["interactive"]["primary"]["id"]]
        self.replay = self.records[self.http["report"]["interactive"]["replay"]["id"]]

    def test_records(self):
        self.assertEqual(verify(self.data), 100)
        self.assertEqual(self.data["stage"], "07.03")
        for path, digest_value in self.data["attachments"].items():
            self.assertEqual(sha256((DOC / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), digest_value)

    def test_omission_invisible_in_pulses(self):
        self.primary["commands"].pop()
        with self.assertRaisesRegex(ValueError, "assignment"):
            verify(self.data)

    def test_missing_repeated_assignment(self):
        self.replay["changes"].pop()
        with self.assertRaisesRegex(ValueError, "journal"):
            verify(self.data)

    def test_swap_same_tick(self):
        self.primary["commands"][:2] = self.primary["commands"][1::-1]
        with self.assertRaisesRegex(ValueError, "assignment"):
            verify(self.data)

    def test_replay_actor(self):
        self.replay["changes"][0]["actor"] = "browser"
        with self.assertRaisesRegex(ValueError, "journal"):
            verify(self.data)

    def test_different_primary(self):
        self.replay["submission"]["originalReceiptSha256"] = self.replay["receipt"]
        with self.assertRaisesRegex(ValueError, "receipt requested"):
            verify(self.data)

    def test_control_binding(self):
        self.replay["binding"] = EMPTY
        with self.assertRaisesRegex(ValueError, "Unbound"):
            verify(self.data)

    def test_orphan(self):
        orphan = self.http["report"]["orphan"]["final"]["id"]
        self.records[orphan]["control"]["action"] = "run"
        with self.assertRaisesRegex(ValueError, "Orphan"):
            verify(self.data)

    def test_changed_unsaved_source(self):
        record = self.records[self.http["report"]["designer"]["replay"]["id"]]
        record["job"]["initial"]["source"]["amplitude"] = 1
        with self.assertRaisesRegex(ValueError, "changed original"):
            verify(self.data)

    def test_cancelled_match(self):
        self.http["report"]["cancelBeforeStart"]["comparison"] = "match"
        with self.assertRaisesRegex(ValueError, "first difference"):
            verify(self.data)

    def test_report_first_correct_sample(self):
        item = self.http["report"]["different"]["replay"]
        item["firstDifference"] = DIFFERENCE.replace("123", "124")
        with self.assertRaisesRegex(ValueError, "first difference"):
            verify(self.data)

    def test_foreign_marker(self):
        self.site["control"]["cases"]["foreignBinding"]["preserved"] = "receipt.json"
        with self.assertRaisesRegex(ValueError, "foreign file"):
            verify(self.data)

    def test_browser_retry(self):
        self.web["report"]["commands"][7]["command"] = "altered"
        with self.assertRaisesRegex(ValueError, "reuse the command"):
            verify(self.data)

    def test_publication_is_separate(self):
        self.web["report"]["interactive"]["matchesArchive"] = True
        with self.assertRaisesRegex(ValueError, "Publication"):
            verify(self.data)

    def test_keyboard_focus(self):
        self.web["report"]["confirmations"][2]["focus"] = "queueReplayCancel"
        with self.assertRaisesRegex(ValueError, "focus"):
            verify(self.data)

    def test_hidden_confirmation(self):
        self.web["report"]["confirmations"][0]["boxes"]["queueReplay"]["bottom"] = 2000
        with self.assertRaisesRegex(ValueError, "Clipped"):
            verify(self.data)

    def test_partial_status(self):
        self.native["report"]["geometry"][2]["rows"][0]["status"]["width"] = 14
        with self.assertRaisesRegex(ValueError, "Truncated status"):
            verify(self.data)

    def test_hidden_header(self):
        self.native["report"]["geometry"][1]["headers"][4]["x"] += 15
        with self.assertRaisesRegex(ValueError, "Truncated table header"):
            verify(self.data)


if __name__ == "__main__":
    unittest.main()
