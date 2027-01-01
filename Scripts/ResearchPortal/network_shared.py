"""Two researchers, one project, two independent queues and immutable Fig5 measurements."""
import base64
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import uuid

import network_inspect as api
from dispatch_integration import Session, read, require, sha, stop, until


TRACES = {2: "4ae0aae86e4acb5244ce8b69def03608ef7f4659ab8bf3238ac1b9574b0a5f4e",
          3: "08e67e530272d6be02201eccbd5b97e1043adaef58bb16b6df43906df99b8dcb"}
FINAL = {"failed", "completed", "cancelled"}
# Canonical JSON of the five LF inputs, independently reconstructed by test_network_shared.
SNAPSHOTS = {2: "0d11e78547d488bdfdd90018edf4da903fc3224a77911a32f45fd471b6648c9f",
             3: "508700eb4c456c8bc7b6ee3735ffa950f84b762ff9e98316f7d462e851e30fb3"}


def snapshot_bytes(reply, link, row):
    ns = row["ns"]
    expected = dict(link, ok=True, owner=row["owner"], id=row["id"], ns=ns, receiptSha256=row["receiptSha256"])
    require(row["state"] == "completed" and row["ticks"] == 3200 and ns in SNAPSHOTS, "Incomplete project")
    require(set(reply) == set(expected) | {"files", "filesSha256"} and reply["ok"] is True and
            type(reply["ns"]) is int and all(reply[k] == v for k, v in expected.items()), "Wrong snapshot address")
    encoded = reply["files"]
    require(isinstance(encoded, dict) and set(encoded) == set(api.NAMES), "Wrong snapshot filenames")
    require(api.digest(encoded) == reply["filesSha256"] == SNAPSHOTS[ns], "Wrong Fig5 snapshot")
    return {name: base64.b64decode(encoded[name], validate=True) for name in api.NAMES}


def uid():
    return str(uuid.uuid4())


class Researcher:
    def __init__(self, base, args, pair, keys, member, certificate, stack):
        folder = base / ("member-"+member)
        folder.mkdir()
        self.id = member
        self.client = Session(folder, args.portal, args.dispatcher, args.console, args.project)
        self.s = self.client
        stack.callback(self.s.close)
        config = api.export(folder/"client.json", dict(version=1, identity=api.identity(keys, certificate),
            servers=[dict(pair, id="win", title=api.TITLES["win"], member=member)]))
        self.s.manager_args += ["--servers", config]
        self.s.start_manager()
        self.s.start_web()
        info = api.inspect(self.s, "win")
        api.check(info, "win", pair["engineSha256"], api.project_id(self.s.project), member, pair["machine"])
        self.link = dict(server="win", binding=info["binding"])

    def request(self, action, **args):
        return dict(self.link, action="project"+action, **args)

    def send(self, message, error=None):
        data = api.call(self.s, message, 409 if error else 200)
        if error:
            require(data == {"ok": False, "error": error}, f"{message['action']} expected {error}, received {data}")
        else:
            require(all(data.get(k) == v for k, v in self.link.items()), "Wrong service response")
        return data

    def rows(self):
        data = self.send(self.request("Runs", offset=0))
        require(data["offset"] == 0 and data["total"] == len(data["runs"]), "Unexpected backlog")
        return data["runs"]

    def wait(self, key, state):
        def query():
            row, = [v for v in self.rows() if v["id"] == key]
            if row["state"] == state:
                return row
            require(row["state"] not in FINAL, f"Unexpected terminal state: {row}")
        return until(query, 90)

    def start(self, ns, paused, parent=None):
        parent = parent or {}
        return self.request("Start", command=uid(), ns=ns, paused=paused, parentOwner=parent.get("owner", ""),
                            parentRun=parent.get("id", ""), parentReceiptSha256=parent.get("receiptSha256", ""))

    def control(self, action, row):
        return self.request(action, id=row["id"], owner=row["owner"], command=uid())

    def lookup(self, message):
        return self.request("Lookup", command=message["command"])

    def result(self, row):
        request = self.request("Result", id=row["id"], owner=row["owner"], receiptSha256=row["receiptSha256"])
        data = self.send(request)
        trace = base64.b64decode(data["trace"], validate=True)
        require(len(trace) == 3200*9*8 and data["ns"] == row["ns"] and
                data["id"] == row["id"] and data["owner"] == row["owner"] and
                data["receiptSha256"] == row["receiptSha256"] and
                sha256(trace).hexdigest() == data["traceSha256"] == TRACES[row["ns"]], "Wrong result")
        return trace

    def snapshot(self, row):
        request = self.request("Snapshot", owner=row["owner"], id=row["id"], receiptSha256=row["receiptSha256"])
        return snapshot_bytes(self.send(request), self.link, row)


def check_copy(session, contents):
    with TemporaryDirectory(prefix="received-", dir=session.home.parent) as tmp:
        folder = Path(tmp) / "copy"
        folder.mkdir()
        for name in api.NAMES:
            (folder / name).write_bytes(contents[name])
        proc = subprocess.run([session.console, "--check-config", "copy/project.ini"], cwd=tmp, env=session.env,
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=60,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        require(proc.returncode == 0 and b"Configuration is VALID" in proc.stdout and
                b"Channels loaded: 1/1" in proc.stdout, "Received project cannot be opened")
        require({f.name: f.read_bytes() for f in folder.iterdir()} == contents, "Validation changed the copy")


def check_snapshots(a, b, result):
    # A primary and its repeat have identical inputs but distinct owners and receipts.
    rows = result["runs"]
    checked = {}
    for row in rows:
        reader = b if row["owner"] == a.id else a
        twin, = [v for v in rows if v["ns"] == row["ns"] and v["owner"] == reader.id]
        require(twin["receiptSha256"] != row["receiptSha256"], "Reused snapshot receipt")
        reader.send(reader.request("Snapshot", owner=row["owner"], id=row["id"],
                                   receiptSha256=twin["receiptSha256"]), "result_unavailable")
        contents = reader.snapshot(row)
        stored = result["files"][row["id"]]
        require(all(sha256(body).hexdigest() == stored["snapshot/"+name] for name, body in contents.items()),
                "Received files differ from committed inputs")
        if not row["parentRun"]:
            check_copy(reader.s, contents)
        checked[row["id"]] = dict(reader=reader.id, filesSha256=SNAPSHOTS[row["ns"]],
                                  rejectedReceipt=twin["receiptSha256"], validated=not row["parentRun"])
    require(len(checked) == 4 and a.rows() == b.rows() == rows, "Reading snapshots changed the queue")
    return checked


def compare(first, second):
    difference = 0.
    for tick, (a, b) in enumerate(zip(struct.iter_unpack("<9d", first), struct.iter_unpack("<9d", second))):
        require(a[:2] == b[:2] and a[5:] == b[5:], "Clock, IaF or stimulus changed")
        require(abs(a[0] - tick/8000.) <= 1e-12 and abs(a[1] - (tick+1)/8000.) <= 1e-12, "Invalid clock")
        require(a[8] == (800 <= tick < 808 or 2400 <= tick < 2408), "Wrong pulse timing")
        difference = max(difference, abs(a[2]-b[2]))
    require(abs(difference-.00450076951791) < 1e-14, difference)
    return difference


def run_dir(workspace, row):
    return workspace / "owners" / row["owner"] / "runs" / row["id"]


def files(workspace, row):
    folder = run_dir(workspace, row)
    items = ["submission.json", "request.json", "inputs.json", "receipt.json"]
    items += ["snapshot/"+name for name in api.NAMES]
    result = {key: sha(folder / key) for key in items}
    require(result["receipt.json"] == row["receiptSha256"], "Wrong receipt")
    record = read(folder/"submission.json")
    require(record["requestSha256"] == result["request.json"] and record["id"] == row["id"], "Mixed provenance")
    for key in ("parentOwner", "parentRun", "parentReceiptSha256", "ns"):
        require(record["submission"][key] == row[key], "Parent changed "+key)
    return result


def two_owners(a, b, workspace):
    require(a.link != b.link and a.rows() == b.rows() == [], "Fresh project expected")
    legacy = a.start(2, True)
    start = dict(legacy, transfer="files")
    api.call(a.s, dict(start, transfer="auto"), 400)
    api.call(a.s, dict(start, ns=4), 400)
    api.call(a.s, dict(start, owner=b.id), 400)
    api.call(a.s, dict(start, parentRun="55"), 400)
    b.send(start, "server_changed")
    a.send(a.lookup(start), "unknown_command")
    key = a.send(start)["id"]
    require(key == a.send(start)["id"] == a.send(a.lookup(start))["id"], "Lost submission")
    a.send(dict(start, ns=3), "command_conflict")
    a.send(legacy, "command_conflict")
    b.send(b.lookup(start), "unknown_command")
    paused = a.wait(key, "paused")
    require(paused["owner"] == a.id and paused["ticks"] == 0, "Wrong initial pause")
    for action in ("Pause", "Resume", "Cancel"):
        b.send(b.control(action, paused), "access_denied")
    forged = dict(b.control("Resume", paused), owner=b.id)
    b.send(forged, "unknown_run")
    b.send(b.start(2, False, dict(paused, receiptSha256="a"*64)), "parent_changed")
    other = dict(b.start(3, False), transfer="files")
    second = b.wait(b.send(other)["id"], "completed")
    require(second["owner"] == b.id and b.wait(key, "paused") == paused, "Independent work interrupted")
    resume = a.control("Resume", paused)
    require(a.send(resume)["id"] == key, "No resume")
    first = a.wait(key, "completed")
    require(a.send(resume)["id"] == key, "Same command must remain acknowledged")
    require(a.rows() == b.rows() and len(a.rows()) == 2, "Project lists differ")
    originals = [first, second]
    frozen = [files(workspace, item) for item in originals]
    x, y = a.result(first), a.result(second)
    require(b.result(first) == x and b.result(second) == y, "Researchers see different data")
    delta = compare(x, y)
    a.send(a.start(2, False, second), "parent_changed")
    b.send(dict(b.start(2, False, first), parentReceiptSha256="a"*64), "parent_changed")
    a.send(a.request("Result", owner=b.id, id=second["id"], receiptSha256="b"*64), "result_unavailable")
    one = a.start(3, False, second)
    two = b.start(2, False, first)
    id1, id2 = a.send(one)["id"], b.send(two)["id"]
    repeat_a, repeat_b = a.wait(id1, "completed"), b.wait(id2, "completed")
    rows = a.rows()
    require(len(rows) == len({row["id"] for row in rows}) == 4 and rows == b.rows(), "Duplicate or missing calculation")
    for actor, request, parent, copy, signal in [(a, one, second, repeat_a, y), (b, two, first, repeat_b, x)]:
        require(actor.send(request)["id"] == copy["id"] and copy["owner"] == actor.id and
                copy["parentOwner"] == parent["owner"] and copy["parentRun"] == parent["id"] and
                copy["parentReceiptSha256"] == parent["receiptSha256"] and
                copy["receiptSha256"] != parent["receiptSha256"] and actor.result(copy) == signal, "Repeat changed")
    require(frozen == [files(workspace, item) for item in originals], "Previous files modified by repeat")
    for row in rows:
        submission = read(run_dir(workspace, row)/"submission.json")["submission"]
        if row["parentRun"]:
            require("filesSha256" not in submission, "Legacy repeat marked as transferred")
        else:
            require(submission["filesSha256"] == SNAPSHOTS[row["ns"]], "Unverified transfer")
    require(not a.send(a.request("Runs", offset=50))["runs"], "Unexpected second page")
    return dict(runs=rows, files={row["id"]: files(workspace, row) for row in rows}, difference=delta,
                hashes={str(n): TRACES[n] for n in (2, 3)}, rejectedOtherControls=3)

def cleanup(a, b):
    # The fixture owns both participants. Drain only these private queues.
    for ref in (a, b):
        for row in ref.rows():
            if row["owner"] == ref.id and row["state"] not in FINAL:
                ref.send(ref.control("Cancel", row))
    until(lambda: all(item["state"] in FINAL for item in a.rows()), 30)


def trial(args, base, browser=None, exercise=None):
    keys = base/"certificates"
    keys.mkdir()
    pins = api.provision(args.openssl, keys)
    service = base/"server"
    workspace = service/"workspace"
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    with ExitStack() as stack:
        pair = stack.enter_context(api.service(session, args, service, keys, pins, args.console))
        a, b = [Researcher(base, args, pair, keys, member, certificate, stack)
                for member, certificate in (("151", "member"), ("152", "colleague"))]
        stack.callback(cleanup, a, b)
        if browser:
            from playwright.sync_api import sync_playwright
            if exercise is None:
                from browser_shared import exercise
            with sync_playwright() as pw:
                proc = getattr(pw, browser).launch()
                try:
                    result = exercise(proc.new_page(), proc.new_page(), a.s.url, b.s.url, args.out or base/"screens")
                finally:
                    proc.close()
            rows = a.rows()
            require(len(rows) == 4 and all(row["state"] == "completed" for row in rows), "Browser work incomplete")
            for row in rows:
                a.result(row)
                b.result(row)
            result.update(runs=rows, files={row["id"]: files(workspace, row) for row in rows})
        else:
            result = two_owners(a, b, workspace)
        result["snapshots"] = check_snapshots(a, b, result)
        for ref in (a, b):
            require(not ref.s.api()["runs"], "Published a local queue")
            require({p.name: sha(p) for p in ref.s.project.iterdir()} == ref.s.before, "Client source changed")
        require(api.project_id(service/"Fig5") == api.project_id(session.project), "Service source changed")
    result["status"] = "passed"
    return result


def execute(runner):
    options = api.options()
    if options.out:
        options.out.mkdir(parents=True, exist_ok=False)
    for channel in options.browser or [None]:
        with TemporaryDirectory(prefix="nm-shared-") as tmp:
            report = runner(options, Path(tmp), channel)
            report["binaries"] = {name: sha(getattr(options, name)) for name in
                                  ("console", "compute", "dispatcher", "portal")}
        if options.out:
            api.export(options.out/((channel or "http")+".json"), report)
        print("Shared project passed", channel or "http", [row["ns"] for row in report["runs"]])


if __name__ == "__main__":
    execute(trial)
