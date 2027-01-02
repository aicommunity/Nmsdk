"""Two researchers, one project, two independent queues and immutable Fig5 measurements."""
import base64
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import shutil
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
NESTED_NAMES = ("Data/Model_00.xml", "Data/Parameters_00.xml", "README.md", "View/Interface.xml", "project.ini")
NESTED_SNAPSHOTS = {2: "c9f38e8f753610f26d94f91ebc3dbfc077f1657da7925a3d51e47d0d45519f62",
                    3: "b5f10fc9d534bbbdb366b4da6bb75e73fb44700e7fd09af8a8053f3a88237619"}


def snapshot_layout(names):
    keys = set(names)
    if keys == set(NESTED_NAMES):
        return NESTED_NAMES, NESTED_SNAPSHOTS
    require(keys == set(api.NAMES), "Wrong snapshot filenames")
    return api.NAMES, SNAPSHOTS


def snapshot_digest(contents):
    return api.digest({name: base64.b64encode(body).decode("ascii") for name, body in contents.items()})


def snapshot_bytes(reply, link, row):
    ns = row["ns"]
    expected = dict(link, ok=True, owner=row["owner"], id=row["id"], ns=ns, receiptSha256=row["receiptSha256"])
    require(row["state"] == "completed" and row["ticks"] == 3200 and
            type(ns) is int and ns in SNAPSHOTS, "Incomplete project")
    require(set(reply) == set(expected) | {"files", "filesSha256"} and reply["ok"] is True and
            type(reply["ns"]) is int and all(reply[k] == v for k, v in expected.items()), "Wrong snapshot address")
    encoded = reply["files"]
    require(isinstance(encoded, dict) and all(isinstance(v, str) for v in encoded.values()), "Wrong snapshot data")
    names, fingerprints = snapshot_layout(encoded)
    require(api.digest(encoded) == reply["filesSha256"] == fingerprints[ns], "Wrong Fig5 snapshot")
    return {name: base64.b64decode(encoded[name], validate=True) for name in names}


def uid():
    return str(uuid.uuid4())


class Researcher:
    def __init__(self, base, args, pair, keys, member, certificate, stack, extra=None):
        folder = base / ("member-"+member)
        folder.mkdir()
        self.id = member
        self.client = Session(folder, args.portal, args.dispatcher, args.console, args.project)
        self.s = self.client
        stack.callback(self.s.close)
        servers = [dict(pair, id="win", title=api.TITLES["win"], member=member)]
        if extra:
            servers.append(dict(extra, id="other", title="Проект 02", member=member))
            servers.append(dict(pair, id="alias", title="Проект 01 (копия адреса)", member=member))
        config = api.export(folder/"client.json", dict(version=1, identity=api.identity(keys, certificate),
                                                     servers=servers))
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

    def start(self, ns, paused, parent=None, *, transfer=None):
        parent = parent or {}
        start = self.request("Start", command=uid(), ns=ns, paused=paused, parentOwner=parent.get("owner", ""),
                             parentRun=parent.get("id", ""), parentReceiptSha256=parent.get("receiptSha256", ""))
        if transfer is not None:
            require(transfer in ("files", "nested"), "Unknown transfer mode")
            start["transfer"] = transfer
        return start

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


def check_signals(folder, trace):
    """Rebuild the worker's little-endian rows from the three named Recorder outputs."""
    row = struct.Struct("<9d")
    require(len(trace) == 3200 * row.size, "Wrong trace size")
    outputs, signals = {}, []
    for model, width in (("CSNM", 5), ("IaF", 5), ("PGenerator", 3)):
        name = model + ".Output.txt"
        body = (folder / name).read_bytes()
        outputs[name] = sha256(body).hexdigest()
        lines = body.splitlines()
        require(len(lines) == 3200, "Wrong row count: " + name)
        signals.append((model, width, lines))
    errors = [0.] * 9
    rebuilt = sha256()
    for tick, reference in enumerate(row.iter_unpack(trace)):
        # Each file records t0 and the zero-based tick. The end of the interval
        # is the next clock boundary, not the rounded sum t0 + 1/8000.
        actual = [tick / 8000., (tick + 1) / 8000.]
        for model, width, lines in signals:
            values = [float(token.replace(b",", b".")) for token in lines[tick].split()]
            require(len(values) == width and all(map(math.isfinite, values)) and
                    values[:2] == [tick, actual[0]], f"Invalid {model} row or clock at tick {tick}")
            actual.extend(values[2:])
        for column, (got, want) in enumerate(zip(actual, reference)):
            require(math.isfinite(want), f"Invalid reference at tick {tick}, column {column}")
            errors[column] = max(errors[column], abs(got - want))
            require(got == want, f"Tick {tick}, column {column}: {got} != {want}")
        # Recorder writes 17 significant digits. Also catch changes to signed zero.
        rebuilt.update(row.pack(*actual))
    digest = sha256(trace).hexdigest()
    require(rebuilt.hexdigest() == digest, "Different binary Fig5 trace")
    return dict(rows=3200, columns=9, trace=digest, maxError=max(errors), errors=errors, outputs=outputs)


def check_copy(session, contents, trace=None):
    names, fingerprints = snapshot_layout(contents)
    pin = snapshot_digest(contents)
    require(pin in fingerprints.values(), "Unapproved Fig5 copy")
    if trace is not None:
        ns = next(n for n, value in fingerprints.items() if value == pin)
        require(sha256(trace).hexdigest() == TRACES[ns], "Trace does not belong to this Fig5 copy")
    with TemporaryDirectory(prefix="received-", dir=session.home.parent) as tmp:
        work = Path(tmp).resolve()
        folder, runtime, profile = work / "copy", work / "Runtime", work / "profile"
        runtime.mkdir()
        profile.mkdir()
        for name in names:
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(contents[name])
        # Startup logs and project history are relative to the executable on
        # both platforms. Keep those, profiles and the working directory private.
        original = Path(session.console).resolve(strict=True)
        console = runtime / original.name
        shutil.copy2(original, console)
        env = {k: v for k, v in session.env.items() if not k.startswith("NMSDK_")}
        for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME",
                    "XDG_CACHE_HOME", "XDG_DATA_HOME", "TEMP", "TMP", "TMPDIR"):
            env[key] = str(profile)
        search = "PATH" if os.name == "nt" else "LD_LIBRARY_PATH"
        env[search] = os.pathsep.join(filter(None, (str(original.parent), str(original.parent / "lib"),
                                                   env.get(search))))

        def run(*args):
            proc = subprocess.run([console, *args], cwd=work, env=env, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=60,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            require(proc.returncode == 0, f"Fig5 {args[0]} failed ({proc.returncode})")
            require(all((folder / name).read_bytes() == contents[name] for name in names),
                    f"Fig5 {args[0]} changed the copy")
            return proc.stdout

        report = run("--check-config", "copy/project.ini")
        require(b"Configuration is VALID" in report and b"Channels loaded: 1/1" in report,
                "Received project cannot be opened")
        require({f.relative_to(folder).as_posix() for f in folder.rglob("*") if f.is_file()} == set(names),
                "Validation added files")
        if trace is not None:
            run("--config", "copy/project.ini", "--start-calc", "--calc-time", "0.4", "--exit-after-calc")
            return dict(check_signals(folder / "StatisticLog", trace), unchanged=True)


def check_snapshots(a, b, result):
    # A repeat can use a different file layout for the same model.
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
        pin = snapshot_digest(contents)
        nested = pin == NESTED_SNAPSHOTS[row["ns"]]
        item = dict(reader=reader.id, filesSha256=pin, rejectedReceipt=twin["receiptSha256"],
                    validated=nested or not row["parentRun"])
        if nested:
            item["calculation"] = check_copy(reader.s, contents, reader.result(row))
        elif item["validated"]:
            check_copy(reader.s, contents)
        checked[row["id"]] = item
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
    result = {key: sha(folder / key) for key in items}
    snapshot = folder / "snapshot"
    entries = {p.relative_to(snapshot).as_posix(): p for p in snapshot.rglob("*")}
    require(not snapshot.is_symlink() and not any(p.is_symlink() for p in entries.values()), "Linked snapshot")
    names, fingerprints = snapshot_layout(name for name, p in entries.items() if p.is_file())
    require(set(entries) == set(names) | ({"View", "Data"} if names == NESTED_NAMES else set()),
            "Extra snapshot entries")
    contents = {name: entries[name].read_bytes() for name in names}
    pin = snapshot_digest(contents)
    require(pin == fingerprints.get(row["ns"]), "Unexpected saved snapshot")
    result.update({"snapshot/"+name: sha256(body).hexdigest() for name, body in contents.items()})
    require(result["receipt.json"] == row["receiptSha256"], "Wrong receipt")
    record = read(folder/"submission.json")
    require(record["requestSha256"] == result["request.json"] and record["id"] == row["id"], "Mixed provenance")
    if names == NESTED_NAMES or "filesSha256" in record["submission"]:
        require(record["submission"].get("filesSha256") == pin, "Wrong submission snapshot")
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
    # Only the disposable workstation copy changes. The worker has already
    # received a different, immutable revision and must remain controllable.
    local = a.s.project / "Model_00.xml"
    original = local.read_bytes()
    try:
        local.write_bytes(original + b"\n")
        require(a.rows() == b.rows(), "Local edit hid the shared history")
        require(a.send(a.lookup(start))["id"] == key, "Local edit hid a recorded command")
        require(api.inspect(a.s, "win", 409)["error"] == "project_changed", "Edit passed reinspection")
        a.send(dict(a.request("Runs", offset=0), binding=b.link["binding"]), "project_changed")
        for transfer in (None, "files", "nested"):
            refused = a.start(3, False, transfer=transfer)
            a.send(refused, "local_project_changed")
            a.send(a.lookup(refused), "unknown_command")
        require(a.send(resume)["id"] == key, "No resume after editing client project")
        first = a.wait(key, "completed")
        require(a.result(first) == b.result(first), "Local edits changed the completed result")
        require(a.snapshot(first) == b.snapshot(first), "Local edits changed the stored project")
        require(local.read_bytes() == original + b"\n", "Local edit overwritten")
    finally:
        local.write_bytes(original)
    require(api.inspect(a.s, "win")["binding"] == a.link["binding"], "Restored model lost binding")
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
                hashes={str(n): TRACES[n] for n in (2, 3)}, rejectedOtherControls=3,
                editedClient=dict(history=True, lookup=True, resume=True, result=True, snapshot=True,
                                  refusedNewStarts=3, localEditPreserved=True))

def cleanup(a, b):
    # The fixture owns both participants. Drain only these private queues.
    for ref in (a, b):
        for row in ref.rows():
            if row["owner"] == ref.id and row["state"] not in FINAL:
                ref.send(ref.control("Cancel", row))
    until(lambda: all(item["state"] in FINAL for item in a.rows()), 30)


def trial(args, base, browser=None, exercise=None, *, independent=False):
    keys = base/"certificates"
    keys.mkdir()
    pins = api.provision(args.openssl, keys)
    service = base/"server"
    workspace = service/"workspace"
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    with ExitStack() as stack:
        pair = stack.enter_context(api.service(session, args, service, keys, pins, args.console))
        extra = None
        if independent:
            extra = stack.enter_context(api.service(session, args, base/"other", keys, pins, args.console, "32"))
        a, b = [Researcher(base, args, pair, keys, member, certificate, stack, extra)
                for member, certificate in (("151", "member"), ("152", "colleague"))]
        stack.callback(cleanup, a, b)
        if browser:
            from playwright.sync_api import sync_playwright
            if exercise is None:
                from functools import partial
                from browser_shared import exercise
                exercise = partial(exercise, project=a.s.project)
            with sync_playwright() as pw:
                proc = getattr(pw, browser).launch()
                try:
                    result = exercise(proc.new_page(), proc.new_page(), a.s.url, b.s.url, args.out or base/"screens")
                finally:
                    proc.close()
            if independent:
                info = api.inspect(a.s, "other")
                api.check(info, "other", extra["engineSha256"], api.project_id(a.s.project), a.id, extra["machine"])
                link = dict(server="other", binding=info["binding"])
                listing = api.call(a.s, dict(link, action="projectRuns", offset=0))
                row, = listing["runs"]
                require(row["owner"] == a.id and row["id"] == result["independent"]["id"] and
                        row["ns"] == 3 and row["state"] == "completed", "Unexpected independent queue")
                trace = api.call(a.s, dict(link, action="projectResult", owner=a.id, id=row["id"],
                                           receiptSha256=row["receiptSha256"]))
                require(trace["receiptSha256"] == row["receiptSha256"] and
                        sha256(base64.b64decode(trace["trace"], validate=True)).hexdigest() ==
                        trace["traceSha256"] == TRACES[3], "Independent calculation differed")
                result["independent"]["traceSha256"] = trace["traceSha256"]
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
