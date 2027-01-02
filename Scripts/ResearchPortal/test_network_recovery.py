"""Verify service recovery, explicit retry, distinct workstations and experiment isolation."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest
from uuid import UUID

from network_inspect import check, digest, project_id, require
from test_network_selection import DOC, PROJECT, VARIANTS, fingerprint
from test_network_shared import variant


def check_run(row, who, segments, state):
    ticks = 3200 if state == "completed" else 0
    require(row["owner"] == who and row["ns"] == segments and row["id"].isdigit() and
            row["state"] == state and row["ticks"] == ticks, "Wrong execution")
    if ticks:
        fingerprint(row["receiptSha256"])
    else:
        require(row["receiptSha256"] == "", "Unfinished run published a result")


def validate(data):
    require(data["scope"] == "10.03" and data["status"] == "passed", "Recovery series")
    groups = data["hosts"]
    project = project_id(PROJECT)
    require(set(groups) == {"local", "W15", "L11", "L12"}, "Missing host")
    workspaces, actions, identities = set(), set(), set()

    def collect(case):
        fingerprint(case["logSha256"])
        require(case["status"] == "passed", "Incomplete operation")
        for value in case["binaries"].values():
            fingerprint(value)
        for row in case.get("runs", []):
            require(row["id"] not in identities, "Duplicate run")
            identities.add(row["id"])

    def remember(command):
        key = command["command"]
        require(key == str(UUID(key)) and UUID(key).int and key not in actions, "Duplicate command")
        actions.add(key)

    for name, group in groups.items():
        service, loss = group["service"], group["link"]
        collect(service)
        collect(loss)
        reference = service["binaries"]
        require(loss["binaries"] == {k: reference[k] for k in ("console", "portal", "dispatcher")} and
                loss["project"] == project and loss["offline"] == "server_unavailable", "Wrong transport build")
        require([(v["action"], v["error"]) for v in loss["records"]] ==
                [("project"+a, "server_unavailable" if a == "Lookup" else "outcome_unknown")
                 for a in ("Start", "Lookup", "Pause", "Resume", "Cancel")] and
                all(0 < row["requestBytes"] < 512*1024 for row in loss["records"]), "Incorrect delivery inference")
        profile, other, restored = service["profiles"]
        require(profile == restored and profile["workspaceId"] != other["workspaceId"] and
                other["binding"] != profile["binding"], "Store continuity")
        for info in (profile, other):
            check(info, "win", reference["console"], project)
            require(info["workspaceId"] not in workspaces and info["platform"] ==
                    ("Linux" if name.startswith("L") else "Windows"), "Reused storage")
            workspaces.add(info["workspaceId"])
        require(service["workerPid"] > 0 and service["preservedWorker"] and service["separateClientKeys"] and
                service["unavailability"] == "server_unavailable" and service["trace"] == VARIANTS["two"],
                "Worker did not survive")
        require(set(service["rejected"]) == {"duplicateService", "newMachine", "newWorkspace", "wrongStoreMachine",
                "foreignLookup", "foreignResume", "missingCommand", "changedSubmission", "damagedIdentity"},
                "Missing negative case")
        rows = {r["owner"]: r for r in service["runs"]}
        require(len(service["runs"]) == len(rows) == 2, "Additional calculation")
        one, two = rows["151"], rows["152"]
        check_run(one, "151", 2, "completed")
        check_run(two, "152", 3, "cancelled")
        require(one["receiptSha256"] == service["files"]["receipt.json"] and
                service["resume"]["id"] == one["id"] and service["cancel"]["id"] == two["id"] and
                service["start"]["binding"] == service["resume"]["binding"] == profile["binding"] and
                service["cancel"]["binding"] != profile["binding"] and service["start"]["paused"], "Wrong receipt")
        for key in ("start", "resume", "cancel"):
            remember(service[key])
        channels = set(group) - {"service", "link"}
        require(channels == (set() if name == "W15" else {"chromium", "firefox"}), "Missing browser")
        for channel in channels:
            test = group[channel]
            collect(test)
            require(test["binaries"] == reference and test["browser"] == channel and len(test["screenshots"]) == 2,
                    "Wrong browser executable")
            for value in test["screenshots"].values():
                fingerprint(value)
            require([(v["measured"], v["marks"]) for v in test["personal"]] ==
                    [(True, [913, 924]), (False, [None, 895])] and len({v["sha256"] for v in test["personal"]}) == 2,
                    "Mixed coursework")
            commands = test["commands"]
            require([cmd["action"] for cmd in commands] ==
                    ["projectStart", "projectResume"] + ["projectStart"]*4 and commands[3] == commands[4],
                    "Unexpected transmission")
            for cmd in commands[:4]+commands[5:]:
                remember(cmd)
            rows = {r["id"]: r for r in test["runs"]}
            require(len(rows) == 4 and len(test["recovery"]) == 2 and set(rows) == set(test["files"]), "Missing data")
            for record, idx, owner, ns, loss_type, code, repeats in (
                    (test["recovery"][0], 0, "151", 2, "response", 200, 0),
                    (test["recovery"][1], 3, "152", 3, "request", 409, 1)):
                cmd = commands[idx]
                body = json.dumps(cmd, separators=(",", ":")).encode()
                require(record == dict(owner=owner, id=record["id"], command=cmd["command"], dropped=loss_type,
                        lookupStatus=code, explicitRetries=repeats, bodySha256=sha256(body).hexdigest()),
                        "Wrong recovery of the original request")
                row = rows[record["id"]]
                check_run(row, owner, ns, "completed")
                require(not row["parentRun"] and row["ns"] == cmd["ns"], "Wrong source")
                copy, = [v for v in rows.values() if v["parentRun"] == row["id"]]
                check_run(copy, "151" if owner == "152" else "152", ns, "completed")
                require(copy["parentOwner"] == owner and copy["parentReceiptSha256"] == row["receiptSha256"],
                        "Broken lineage")
                for target in (row, copy):
                    files = test["files"][target["id"]]
                    require(files["receipt.json"] == target["receiptSha256"] and
                            all(files["snapshot/"+f["path"]] == f["sha256"] for f in variant(ns)), "Altered receipt")
    hops = data["transitions"]
    require([(r["server"], r["client"]) for r in hops] == [("11", "12"), ("12", "11")], "Missing physical move")
    for record in hops:
        collect(record)
        server, client = [groups["L"+record[k]]["service"]["binaries"] for k in ("server", "client")]
        local = groups["local"]["service"]["binaries"]
        profile, later = record["profile"], record["second"]
        check(profile, "win", server["console"], project, machine=record["server"])
        require(record["pid"] > 0 and profile == later["profile"] and profile["workspaceId"] not in workspaces and
                later["clientProject"] == project and len(set(record["clients"])) == 2, "Wrong transfer")
        workspaces.add(profile["workspaceId"])
        for value in record["clients"]:
            fingerprint(value)
        for key in ("dispatcher", "portal"):
            require(local[key] == record["binaries"][key] and client[key] == later[key], "Mixed desktop binaries")
        for key in ("console", "compute"):
            require(record["binaries"][key] == server[key], "Mixed servers")
        begin, end = record["paused"], record["final"]
        check_run(begin, "151", 2, "paused")
        check_run(end, "151", 2, "completed")
        require(begin == later["paused"] and end == later["final"] and begin["id"] == end["id"] ==
                later["resume"]["id"] and later["trace"] == VARIANTS["two"], "Wrong calculation")
        require(end["id"] not in identities, "Identity reused")
        identities.add(end["id"])
        for cmd in (record["start"], later["resume"]):
            remember(cmd)
            require(cmd["binding"] == profile["binding"], "Wrong session")
        files, records = record["files"], record["records"]
        require(files["receipt.json"] == end["receiptSha256"] and
                all(digest(records[k]) == files[k] for k in ("submission.json", "request.json",
                                                           "receipt.json", "inputs.json")), "Metadata modified")
        initial = records["request.json"]["initial"]
        require(initial["snapshotSha256"] == files["inputs.json"] and initial["engineSha256"] == server["console"] and
                initial["source"]["projectSha256"] == project and initial["source"]["ns"] == 2 and
                records["submission.json"]["submission"]["command"] == record["start"]["command"] and
                records["receipt.json"]["result"]["runId"] == end["id"] and
                records["receipt.json"]["run"]["ownerId"] == "151", "Wrong machine records")
    require(len(identities) == 34 and len(actions) == 46, "Wrong event count")


class RecoveryEvidence(unittest.TestCase):
    def test_worker_loss_and_missing_receipt(self):
        data = json.loads((DOC/"WorkerLoss.json").read_bytes())
        pair = json.loads((DOC/"NetworkBuild.json").read_bytes())["direct"]["L11-L12"]
        linux = data["linux"]
        self.assertEqual(linux["binaries"], pair["info"]["serve"]["binaries"])
        self.assertEqual(linux["restarts"], 2)
        self.assertEqual(linux["calculation"], pair["reports"]["client"]["calculation"])
        self.assertEqual(len(linux["runs"]), 2)
        by_id = {r["id"]:r for r in linux["runs"]}
        self.assertNotEqual(linux["original"], linux["replacement"])
        check_run(by_id[linux["original"]], "151", 2, "failed")
        check_run(by_id[linux["replacement"]], "151", 2, "completed")
        self.assertEqual(set(data["windows"]), {"chromium", "firefox"})
        for trial in data["windows"].values():
            row, = trial["runs"]
            self.assertEqual((row["state"], row["ticks"], row["receiptSha256"]), ("failed", 3200, ""))
            self.assertEqual([(v["member"], v["width"]) for v in trial["views"]], [("151",320), ("152",1360)])
            for view in trial["views"]:
                self.assertIn("Результат не подтверждён", view["text"])
                self.assertEqual("Подготовить расчёт" in view["text"], view["member"] == row["owner"])


    def setUp(self):
        self.data = json.loads((DOC/"ConnectionRecoveryEvidence.json").read_bytes())

    def test_connections(self):
        validate(self.data)

    def test_lost_reply_is_not_failure(self):
        for fault in ("duplicate", "changed command", "offline", "other worker", "workspace", "mark", "control"):
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                data = deepcopy(self.data)
                host = data["hosts"]["L11"]
                if fault == "duplicate":
                    host["service"]["runs"].append(host["service"]["runs"][0])
                if fault == "changed command":
                    host["firefox"]["commands"][3]["ns"] = 2
                if fault == "offline":
                    host["link"]["records"][0]["error"] = "server_unavailable"
                if fault == "other worker":
                    host["service"]["preservedWorker"] = False
                if fault == "workspace":
                    host["service"]["profiles"][1] = host["service"]["profiles"][0]
                if fault == "mark":
                    host["chromium"]["personal"][1] = host["chromium"]["personal"][0]
                if fault == "control":
                    data["transitions"][0]["second"]["resume"]["id"] = "11"
                validate(data)

    def test_queue_observation_regressions(self):
        data = json.loads((DOC/"ConnectionRecoveryChecks.json").read_bytes())
        for item, digest_hex in data["attachments"].items():
            self.assertEqual(sha256((DOC/item).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), digest_hex)
        old, new, stale = data["before"], data["after"], data["reproduced"]
        for suite, total, tests in ((old, 144, 307), (new, 145, 309)):
            self.assertEqual(len(suite["tests"]), total)
            self.assertEqual(len(set(suite["tests"])), total)
            self.assertEqual(suite["python"], tests)
            fingerprint(suite["logSha256"])
        self.assertEqual(old["failed"], ["ResearchPortal.Schedule.firefox"])
        self.assertIn(old["failed"][0], old["tests"])
        self.assertEqual(new["failed"], [])
        self.assertEqual(set(new["tests"]), set(old["tests"]) | {"ResearchPortal.Network.LostReply"})
        fingerprint(stale["logSha256"])
        self.assertTrue(stale["failed"])
        ids = {stale["observed"], old["originErrorRun"]}
        common = set()
        self.assertEqual(set(data["trials"]), {"chromium", "firefox"})
        for browser, cases in data["trials"].items():
            self.assertEqual(set(cases), {"schedule", "delayed", "native"})
            for mode, trial in cases.items():
                fingerprint(trial["logSha256"])
                result = trial["result"]
                self.assertEqual((result["browser"], result["status"]), (browser, "passed"))
                common.add((result["gui_sha256"], result["driver_sha256"]))
                if mode == "native":
                    self.assertIn("window origin", result["checks"])
                    self.assertEqual(result["native"]["ticks"], 3200)
                    self.assertEqual(result["native"]["amplitude"], 0.5)
                    self.assertFalse(result["native"]["matchesArchive"])
                    self.assertEqual(result["published"]["peak_ticks"], [913, 924])
                    continue
                self.assertEqual((result["ticks"], result["scheduled"], result["cancelled_ticks"]), ("3200", 4, 0))
                self.assertEqual(result["signalSha256"], "f8c47bbcc404878c30a53dabf9019f3f532c59e15289b47754cb192d01d13300")
                self.assertEqual(result["traceSha256"], "04c0bfcf0896812bb9bdff202a3e3924a16002f82a951c036e586b4f14bd714f")
                self.assertEqual([(int(e["completedTicks"]), e["actor"], e["accepted"]) for e in result["changes"]],
                                 [(800, "window", .25), (800, "browser", .75), (801, "browser", .5), (802, "window", .5)])
                run, = {e["runId"] for e in result["changes"]}
                if mode == "delayed":
                    self.assertEqual(trial["observed"], run)
                ids.add(run)
        self.assertEqual(len(common), 1)
        self.assertEqual(len(ids), 6)
