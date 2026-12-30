"""Independently compare accepted Fig5 jobs, receipts and observations across clients."""
from hashlib import sha256
import unittest

from test_worker_schedule_lesson import DOC, EMPTY, digest, read, require


def completed(row, mixed, sample, trace):
    key = row["changes"][0]["runId"] if mixed else row["id"]
    channel = row["changes"][0]["channelId"] if mixed else "1"
    require(all(v.isdecimal() and str(int(v)) == v and 0 < int(v) < 2**64 for v in (key, channel)),
            "Invalid run or channel")
    actors = ("window", "browser", "browser", "window") if mixed else ("browser",) * 4
    expected = [dict(e, actor=actors[n-1], commandId=str(n), channelId=channel, runId=key)
                for n, e in enumerate(sample, 1)]
    require(row["changes"] == expected, "Order, origin or assignment changed")
    require(row["scheduled"] == 4 and row["ticks"] == "3200" and row["outcome"] == "completed",
            "Incomplete run")
    require(all(row[k] == trace[k] for k in ("traceSha256", "signalSha256")), "Different Fig5 response")
    return key


def verify(data):
    primary = read("WorkerSchedule")
    fixed = read("Integration")["observed"]["full_trace_sha256"]
    sample = read("TickJournal")["sample"]["changes"]
    trace = primary["shared"]["cases"]["interactive"]
    require(data["stage"] == "07.02" and data["stage_status"] == "running", "Partial stage only")
    require(set(data["platforms"]) == set(primary["platforms"]), "Expected all five sites")
    ids = set()
    queues = set()
    count = 0
    for node, entry in data["platforms"].items():
        http = entry["delivery"]
        require(http["status"] == "passed" and http["queue"] not in queues, "Queue reused")
        queues.add(http["queue"])
        require(http["corruptions"] == dict(actor="Mismatched Fig5 command 1 at tick 800",
                                            omitted="Missing applied Fig5 command"), "Corruption undetected")
        for field in ("pilot", "repeat"):
            ids.add(completed(http[field], False, sample, trace))
            count += 1
        for field, planned in (("cancelled", 1), ("capacity", 128), ("recovery", 1)):
            row = http[field]
            ids.add(row["id"])
            require(row["outcome"] == "cancelled" and row["scheduled"] == planned and row["changes"] == []
                    and row["ticks"] == "0" and row["signalSha256"] == row["traceSha256"] == EMPTY,
                    "Unexecuted stimulus or sample was counted")
        lost = http["recovery"]
        require(lost["dispatcher"] == "failed" and lost["confirmed"] == 1 and lost["applied"] == 0,
                "Unverified snapshot was accepted")
        old = entry["fixed"]
        require(old["commands"] == 6 and old["runs"] == 3 and old["status"] == "passed"
                and old["native"]["sha256"] == fixed["edited"] and old["published"]["sha256"] == fixed["original"]
                and old["native"]["matchesArchive"] is False, "Fixed-mode regression")
        clients = entry["clients"]
        require(set(clients) == ({"http", "chromium", "firefox"} if node == "local" else {"http"}),
                "Wrong browser coverage")
        for kind, row in clients.items():
            ids.add(completed(row, True, sample, trace))
            count += 1
            require(row["status"] == "passed" and row["commands"] == 8 and row["runs"] == 2
                    and row["cancelled_ticks"] == 0 and (row["browser"] or "http") == kind
                    and row["gui_sha256"] == entry["binaries"]["NeuroModeler"]
                    and row["driver_sha256"] == entry["binaries"]["GuiLayoutAudit"], "Mixed controls")
            if kind != "http":
                require({"omission refused", "journal navigation", "browser input validation"} <= set(row["checks"]),
                        "Browser journal was not exercised")
        if node in {"local", "10.245.1.8", "10.245.1.15"}:
            require(entry["locking"] == dict(status="passed",
                    transient=dict(counters=[1, 1, 0], diagnostic="", outcome="cancelled", ticks=0),
                    persistent=dict(counters=[0, 0, 0], diagnostic="Missing or invalid control record",
                                    outcome="failed", ticks=0)), "Unsafe control retry")
        else:
            require("locking" not in entry, "Windows-only test")
        require(digest({name: row for name, row in entry.items() if name != "checksum"}) == entry["checksum"],
                "Report changed")
    require(len(ids) == count + 15, "Duplicate jobs")
    return count


class ScheduleDeliveryExercise(unittest.TestCase):
    def setUp(self):
        self.data = read("ScheduleDelivery")
        local = self.data["platforms"]["local"]
        self.completed = local["clients"]["http"]
        self.http = local["delivery"]

    def test_runs(self):
        self.assertEqual(verify(self.data), 17)
        notes = (DOC / "ScheduleDelivery.md").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(notes).hexdigest(), self.data["report_sha256_lf"])

    def test_hidden_assignment(self):
        self.completed["changes"].pop()
        with self.assertRaisesRegex(ValueError, "origin or assignment"):
            verify(self.data)

    def test_same_tick_order(self):
        a, b = self.completed["changes"][:2]
        a["order"], b["order"] = b["order"], a["order"]
        with self.assertRaisesRegex(ValueError, "Order"):
            verify(self.data)

    def test_distinct_actors(self):
        self.completed["changes"][2]["actor"] = "window"
        with self.assertRaisesRegex(ValueError, "origin"):
            verify(self.data)

    def test_stop_before_tick_zero(self):
        self.http["capacity"]["changes"] = self.completed["changes"][:1]
        with self.assertRaisesRegex(ValueError, "Unexecuted"):
            verify(self.data)

    def test_missing_input(self):
        self.http["recovery"]["dispatcher"] = "cancelled"
        with self.assertRaisesRegex(ValueError, "snapshot"):
            verify(self.data)

    def test_lock_never_authorizes_a_step(self):
        self.data["platforms"]["local"]["locking"]["transient"]["ticks"] = 1
        with self.assertRaisesRegex(ValueError, "control"):
            verify(self.data)


if __name__ == "__main__":
    unittest.main()
