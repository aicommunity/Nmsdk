"""Verify an unsaved Fig5 background calculation across GUI and dispatcher lifetimes."""
from contextlib import ExitStack, contextmanager
import argparse
import hashlib
import http.client
import json
import math
from pathlib import Path
import re
import struct
import tempfile
from urllib.parse import urlsplit
from uuid import UUID
from xml.etree import ElementTree
import zlib

from designer_integration import Designer, valid_uuid, verify_state
from desktop_integration import environment, fig5, instances_reply, launch, uint64
from dispatch_integration import Session, command, read, require, sha, stop, submit, until
from save_designer import snapshot, update
from smoke import INPUTS


VARIANT = "project:variant:Fig5"
PAPER = "neuron:variant:Fig5"
ADDRESS = ("id", "pid", "project", "revision")


def request(state, paused=True):
    row, = state["channels"]
    return command("submit", experiment=VARIANT, paused=paused, channel=row["channel"],
                   amplitude=row["amplitude"], **{key: state[key] for key in ADDRESS})


def source(message, dirty):
    return dict(dirty=dirty, **{key: message[key] for key in (*ADDRESS, "channel", "command", "amplitude")})


def source_id(value):
    # ExperimentRecord uses compact numeric keys alongside the complete UUIDs.
    prefix = hashlib.sha256(UUID(value).bytes).digest()[:8]
    return str(int.from_bytes(prefix, "big") or 1)


def refused(session, message, error):
    result = session.api(message, status=409)
    require(result == {"ok": False, "error": error}, f"Expected {error}, received {result}")


@contextmanager
def unavailable_storage(session):
    # Occupy the run root in our disposable workspace without changing permissions.
    root = session.home / "runs"
    saved = root.rename(session.home / "held-runs")
    try:
        root.write_bytes(b"occupied")
        yield
    finally:
        if root.is_file():
            root.unlink()
        saved.rename(root)


def send(session, message, *, lose=False):
    # A rejected HTTP envelope need not have a JSON body. For a lost response,
    # wait for acceptance on another connection and never read the first reply.
    address = urlsplit(session.url)
    conn = http.client.HTTPConnection(address.hostname, address.port, timeout=10)
    try:
        conn.request("POST", "/api/runs", json.dumps(message, allow_nan=False).encode(),
                     {"Origin": session.url.rstrip("/"), "X-NeuroModeler": "portal",
                      "Content-Type": "application/json"})
        if lose:
            until(lambda: any(row.get("source", {}).get("command") == message["command"]
                              for row in session.api()["runs"]), 15)
        else:
            response = conn.getresponse()
            require(response.status == 400, f"Malformed request returned HTTP {response.status}")
    finally:
        conn.close()


def refusals(api, first, second):
    s = api.session
    verify_state(first, 1, False)
    verify_state(second, 1, False)
    require(all(first[k] != second[k] for k in ("id", "pid", "project")) and
            first["channels"][0]["channel"] != second["channels"][0]["channel"], "Shared GUI identity")
    invalid = update(api, first, 1.25)
    refused(s, request(invalid), "invalid_amplitude")
    current = update(api, invalid, 0.5)
    message = request(current)
    for bad in (dict(message, amplitude=True), dict(message, amplitude="0.5"), dict(message, extra=True),
                dict(message, paused=1), dict(message, id="0"), dict(message, pid=int(message["pid"])),
                dict(message, project="00000000-0000-0000-0000-000000000000"),
                dict(message, experiment=PAPER), {k: v for k, v in message.items() if k != "channel"}):
        send(s, bad)
    refused(s, request(first), "revision_conflict")
    refused(s, dict(request(current), pid=second["pid"]), "instance_unavailable")
    refused(s, dict(request(current), project=second["project"]), "project_changed")
    refused(s, dict(request(current), channel=second["channels"][0]["channel"]), "channel_changed")
    refused(s, dict(request(current), amplitude=0.75), "revision_conflict")
    require(api.inspect(first["id"]) == current and api.inspect(second["id"]) == second,
            "Refusal changed an open project")
    api.online()
    return current


def check_origin(data, expected):
    require(data["experiment"] == VARIANT and data["source"] == expected
            and data["source"]["dirty"] is expected["dirty"]
            and type(data["source"]["amplitude"]) in (int, float),
            "Wrong live project, channel, command, amplitude or unexpected source fields")


def check_snapshot(s, key, expected):
    directory = s.run_dir(key)
    folder = directory / "snapshot"
    inputs = read(directory / "inputs.json")
    job = read(directory / "request.json")
    origin = inputs["source"]
    require(set(inputs) == {"version", "files", "source"} and inputs["version"] == 2
            and re.fullmatch(r"[a-f0-9]{64}", origin["modelSha256"])
            and origin == dict(expected, modelSha256=origin["modelSha256"]), "Wrong immutable source")
    require(job["run"]["runId"] == key and job["run"]["execution"] == "background"
            and job["run"]["projectId"] == source_id(expected["project"])
            and job["run"]["revision"] == source_id(expected["revision"])
            and job["channels"] == [{"channelId": source_id(expected["channel"]), "targetTicks": "3200",
                                     "frequencyHz": 8000, "controls": []}]
            and job["initial"] == {"experiment": VARIANT, "source": origin,
                                   "engineSha256": sha(s.console),
                                   "snapshotSha256": sha(directory / "inputs.json")},
            "Wrong request binding or unexpected publication")
    require({p.name for p in folder.iterdir()} == set(INPUTS) and not folder.is_symlink(),
            "Unexpected snapshot contents")
    files = []
    for name in sorted(INPUTS):
        path = folder / name
        require(path.is_file() and not path.is_symlink(), f"Not a standalone snapshot file: {name}")
        files.append({"path": name, "bytes": path.stat().st_size, "sha256": sha(path)})
        original = (s.project / name).read_bytes()
        if name in ("Model_00.xml", "Parameters_00.xml"):
            amplitude, = ElementTree.parse(path).findall("./Model/Components/PGenerator/Parameters/Amplitude")
            require(float(amplitude.text) == expected["amplitude"], f"Wrong live amplitude in {name}")
            value = format(expected["amplitude"], ".17g").encode("ascii")
            original = original.replace(b">1</Amplitude>", b">" + value + b"</Amplitude>")
        require(path.read_bytes() == original, f"Unexpected changes to Fig5 input {name}")
    require(files == sorted(inputs["files"], key=lambda item: item["path"]), "Input digest mismatch")
    return sha(directory / "request.json"), origin["modelSha256"]


def measure(s, key, expected):
    check_origin(s.wait(key, "completed"), expected)
    result = s.api(suffix=f"/{key}/result")
    check_origin(result, expected)
    data = result["data"]
    directory = s.run_dir(key)
    output = directory / "output"
    manifest = read(output / "manifest.json")
    receipt = read(directory / "receipt.json")
    end = receipt.pop("result")
    require(receipt == read(directory / "request.json") and end["runId"] == key
            and end["outcome"] == "completed" and end["artifactSha256"] == sha(output / "manifest.json")
            and end["channels"] == [{"channelId": source_id(expected["channel"]), "completedTicks": "3200"}],
            "Final receipt not bound to accepted request")
    trace = output / "trace.bin"
    require(manifest["requestSha256"] == sha(directory / "request.json") and manifest["runId"] == key
            and manifest["traceSha256"] == sha(trace) and trace.stat().st_size == 3200*9*8
            and result["id"] == key and data["kind"] == "run" and data["version"] == 1
            and data["rows"] == len(data["samples"]) == 3200 and data["hz"] == 8000
            and data["columns"] == manifest["columns"] == read(s.portal.parent / "data/Fig5.json")["columns"]
            and data["columns"][8] == "PGenerator.Output", "Unexpected trace format or digest")
    reference = zlib.decompress((s.portal.parent / "data/Fig5.dat").read_bytes()[4:])
    require(hashlib.sha256(reference).hexdigest() ==
            "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e", "Fig5 archive changed")
    responses = hashlib.sha256()
    errors = [0.] * 9
    for i, (row, archived) in enumerate(zip(struct.iter_unpack("<9d", trace.read_bytes()),
                                             struct.iter_unpack("<9d", reference), strict=True)):
        pulse = expected["amplitude"] if 800 <= i < 808 or 2400 <= i < 2408 else 0
        require(all(math.isfinite(x) for x in row) and list(row) == data["samples"][i]
                and abs(row[0] - i/8000) <= 1e-12 and abs(row[1] - (i+1)/8000) <= 1e-12
                and row[8] == pulse, f"Incorrect sample, time or stimulus at tick {i}")
        responses.update(struct.pack("<6d", *row[2:8]))
        for j in range(9):
            errors[j] = max(errors[j], abs(row[j] - archived[j]))
    match = all(e <= (0 if j in (3, 6, 8) else 1e-12) for j, e in enumerate(errors))
    require(result["matchesArchive"] is match and match == (expected["amplitude"] == 1),
            "Archive comparison confused source with numerical agreement")
    if expected["amplitude"] == 0.5:
        # ProjectCopyTest Reopen uses a native saved project, without queue
        # input generation. Compare all six outputs at all 3200 ticks.
        require(responses.hexdigest() == "bf274e41f31163cf9c2dae42a43330c70ad7c168dd2456a53758c53c76d3feaf",
                "Neuron responses differ from the independently reopened project")
        require(all(x > 1e-12 for x in errors[2:8]), "An output was replaced by the archive")
    return {"ticks": 3200, "sha256": sha(trace), "amplitude": expected["amplitude"],
            "responses_sha256": responses.hexdigest(),
            "matchesArchive": match, "max_abs_errors": errors}


class Browser:
    """Observe requests from a live tab. Only the first acknowledgement is discarded."""

    def __init__(self, stack, args, session):
        from playwright.sync_api import expect
        from browser_instances import BrowserObserver
        self.observer = BrowserObserver(stack, args.browser, args.out)
        self.s = session
        self.page = self.observer.page
        self.expect = expect
        self.allowed = self.inspect = self.dropped = None
        self.sent = []
        self.page.on("requestfailed", self.failed)
        self.page.route("**/*", self.route)
        self.panel = self.page.locator("#designerRun")
        self.retry = self.page.locator("#retryCommand")

    def failed(self, req):
        if self.dropped and req.method == "POST" and req.post_data_json == self.dropped:
            self.dropped = None
            return
        self.observer.failures.append(f"{req.failure} {req.url}")

    def route(self, route):
        req = route.request
        if req.url.startswith(self.s.url) and req.method == "GET":
            return route.continue_()
        if req.method == "POST":
            data = req.post_data_json
            if self.inspect and req.url == self.s.url + "api/designer" and data == self.inspect:
                return route.continue_()
            if self.allowed and req.url == self.s.url + "api/runs" and data == self.allowed:
                self.allowed = None
                reply = route.fetch()
                self.sent.append((data, reply.status, reply.json()))
                if len(self.sent) == 1 and reply.status == 200:
                    self.dropped = data
                    return route.abort()
                return route.fulfill(response=reply)
        self.observer.failures.append(f"Unexpected {req.method} {req.url} {req.post_data}")
        return route.abort()

    def check(self, phase):
        require(not self.observer.failures, str(self.observer.failures))
        if self.observer.out:
            self.page.screenshot(path=str(self.observer.out / f"{phase}.png"), full_page=True)

    def start(self, state):
        self.inspect = {"action": "inspect", "id": state["id"]}
        self.page.goto(self.s.url + "#control")
        self.page.locator(f'#instances > li[data-instance-id="{state["id"]}"] button[data-action="inspect"]').click()
        self.expect(self.page.locator("#designerPanel")).to_have_attribute("data-revision", state["revision"])
        start = self.page.locator("#designerRunStart")
        original = self.page.locator("#startPaused").is_checked()
        self.page.locator("#designerValue").fill("0,25")
        self.expect(start).to_be_disabled()
        self.page.locator("#designerReset").click()
        self.page.locator("#designerRunPaused").check()
        start.click()
        self.expect(self.panel).to_have_attribute("data-state", "confirm")
        self.page.locator("#designerRunCancel").click()
        self.expect(self.panel).to_have_attribute("data-state", "idle")
        require(not self.sent, "Cancelled confirmation started a worker")
        with unavailable_storage(self.s):
            self.page.locator("#designerRunPaused").check()
            start.click()
            token = self.panel.get_attribute("data-command")
            self.allowed = dict(request(state), command=token, queue=self.s.api()["queue"])
            self.page.locator("#designerRunCommit").click()
            self.expect(self.panel).to_have_attribute("data-state", "rejected", timeout=15000)
            self.expect(self.retry).to_be_hidden()
            self.expect(start).to_be_enabled()
            self.expect(self.page.locator("#submitRun")).to_be_enabled()
            (_, status, reason), = self.sent
            require(status == 409 and reason == {"ok": False, "error": "snapshot_failed"},
                    f"Unexpected storage rejection: {reason}")
            self.sent.clear()
        self.page.locator("#designerRunPaused").check()
        start.click()
        self.expect(self.panel).to_have_attribute("data-state", "confirm")
        self.expect(self.panel).to_have_attribute("data-revision", state["revision"])
        self.expect(self.panel).to_have_attribute("data-amplitude", "0.5")
        token = self.panel.get_attribute("data-command")
        require(valid_uuid(token) and self.page.locator("#startPaused").is_checked() == original,
                "Missing command identifier or shared pause control")
        self.allowed = dict(request(state), command=token, queue=self.s.api()["queue"])
        self.check("01-confirm")
        self.page.locator("#designerRunCommit").click()
        self.expect(self.panel).to_have_attribute("data-state", "unknown", timeout=15000)
        self.expect(self.retry).to_be_visible()
        self.check("02-lost")
        (message, status, reply), = self.sent
        require(status == 200 and reply == {"ok": True, "id": reply["id"]}, "Lost submission failed")
        return message

    def row(self, key, expected, state):
        row = self.page.locator(f'#runs > li[data-run-id="{key}"]')
        self.expect(row).to_have_attribute("data-state", state, timeout=15000)
        self.expect(row).to_have_attribute("data-experiment", VARIANT)
        for field in ("command", "revision"):
            self.expect(row).to_have_attribute("data-" + field, str(expected[field]))
        self.expect(row).to_have_attribute("data-amplitude", format(expected["amplitude"], "g"))
        self.expect(row.locator(".runSource")).to_be_visible()
        return row

    def detach(self, current, key, expected):
        self.expect(self.page.locator("#designerPanel")).to_have_attribute(
            "data-revision", current["revision"], timeout=12000)
        self.row(key, expected, "paused")
        self.check("03-independent")
        # Keep sessionStorage for the same origin, without any live polling
        # while its desktop processes and dispatcher are being stopped.
        self.page.goto("about:blank")
        self.inspect = None

    def replay(self, key, expected):
        self.page.goto(self.s.url + "#control")
        self.expect(self.retry).to_be_enabled(timeout=12000)
        self.allowed = self.sent[0][0]
        self.retry.click()
        self.expect(self.page.locator("#commandNote")).to_contain_text(key, timeout=12000)
        self.expect(self.retry).to_be_hidden(timeout=12000)
        require(len(self.sent) == 2 and self.sent[0] == self.sent[1]
                and self.sent[1][2]["id"] == key, "Replay changed the request or run")
        self.row(key, expected, "paused")
        self.check("04-replayed")
        self.page.goto("about:blank")

    def results(self, variants):
        self.page.goto(self.s.url + "#control")
        panel = self.page.locator("#runResult")
        for i, (key, expected) in enumerate(variants.items(), 5):
            self.row(key, expected, "completed").locator('[data-action="result"]').click()
            self.expect(panel).to_have_attribute("data-run-id", key)
            self.expect(panel).to_have_attribute("data-experiment", VARIANT)
            self.expect(panel).to_have_attribute("data-revision", expected["revision"])
            self.expect(panel).to_have_attribute("data-amplitude", format(expected["amplitude"], "g"))
            self.expect(panel.locator("#runSource")).to_be_visible()
            self.expect(panel.locator("#runScope")).to_be_visible()
            panel.locator('[data-run-zoom="all"]').click()
            cursor = panel.locator("#runCursor")
            cursor.fill("800")
            self.expect(panel.locator("#runSignal")).to_have_text(format(expected["amplitude"], "g").replace(".", ","))
            cursor.fill("808")
            self.expect(panel.locator("#runSignal")).to_have_text("0")
            cursor.fill("2400")
            self.expect(panel.locator("#runSignal")).to_have_text(format(expected["amplitude"], "g").replace(".", ","))
            self.expect(panel.locator("#runMatch")).to_have_attribute(
                "data-match", str(expected["amplitude"] == 1).lower())
            self.check(f"{i:02}-result")
        self.page.locator("nav a[href='#fig5']").click()
        self.expect(self.page.locator("#count")).to_have_text("0 из 2")
        self.page.locator("nav a[href='#course']").click()
        self.expect(self.page.locator("#skillMeasure")).to_have_text("Ещё не проверено")
        require(not self.observer.failures and len(self.sent) == 2, "Unexpected browser activity")


def altered_inputs(files, old, new):
    altered = files.copy()
    for name in ("Model_00.xml", "Parameters_00.xml"):
        require(files[name].count(old) == 1, f"Expected one {old!r} in {name}")
        altered[name] = files[name].replace(old, new)
    return altered


def unsupported(api, delay_key, gain_key, limit_key):
    s = api.session
    delay, gain = api.inspect(delay_key), api.inspect(gain_key)
    for state in (delay, gain):
        verify_state(state, 1, False)
    limited = api.inspect(limit_key)
    verify_state(limited, 1, False)
    refused(s, request(limited), "unsupported_model")
    refused(s, request(delay), "unsupported_model")
    require(not s.api()["runs"], "A modified generator delay entered the queue")

    # CSNM.Gain is not among the select parameters checked during capture.
    # Only the worker compares the entire initialized model with its owner.
    body = request(gain, paused=False)
    run = s.api(body)["id"]
    row = s.wait(run, "failed")
    check_origin(row, source(body, False))
    folder = s.run_dir(run)
    end = read(folder / "receipt.json")["result"]
    reason = "Fig5 model differs from the selected Designer revision"
    require(row["ticks"] == 0 and row["diagnostic"] == end["diagnostic"] == reason
            and end["outcome"] == "failed" and end["runId"] == run
            and end["channels"] == [{"channelId": source_id(body["channel"]), "completedTicks": "0"}]
            and (folder / "output/trace.bin").read_bytes() == b"",
            f"Different neuron model ran or failed for another reason: {row}")
    s.api(suffix=f"/{run}/result", status=409)
    return run


def exercise(args, stack, base, files):
    instances, copies = base / "instances", base / "copies"
    for folder in (instances, copies, base / "ipc"):
        folder.mkdir(mode=0o700)
    s = Session(base, args.portal, args.dispatcher, args.console, args.project)
    s.env = environment(base, instances)
    s.env["NMSDK_PORTAL_COPIES"] = str(copies)
    stack.callback(s.close)
    known = {}
    delay = altered_inputs(files, b">0.1</Delay>", b">0.2</Delay>")
    gain = altered_inputs(files, b">0.3</Gain>", b">0.25</Gain>")
    limited = files.copy()
    tag = b">0</MaxCalculationModelTime>"
    require(files["project.ini"].count(tag) == 1, "Missing model time limit")
    limited["project.ini"] = files["project.ini"].replace(tag, b">0.1</MaxCalculationModelTime>")
    owners = [launch(stack, args.gui, instances, inputs, known, copies=copies)
              for inputs in (files, files, delay, gain, limited)]
    api = Designer(s, known)
    s.start_manager()
    s.start_web()
    api.online()
    folders = [base / f"desktop-{i:02}" / "Fig5" for i in range(1, len(owners)+1)]
    initial = snapshot(*folders, copies)
    original, clean = (api.inspect(k) for k in owners[:2])
    edited = refusals(api, original, clean)
    failed = unsupported(api, *owners[2:])
    observer = Browser(stack, args, s) if args.browser else None
    if observer:
        message = observer.start(edited)
    else:
        message = request(edited)
        with unavailable_storage(s):
            refused(s, message, "snapshot_failed")
        send(s, message, lose=True)
    row, = [r for r in s.api()["runs"] if r["id"] != failed]
    key = row["id"]
    require(uint64(key), "Wrong background run identifier")
    frozen = source(message, True)
    check_origin(s.wait(key, "paused"), frozen)
    require(s.find(key)["ticks"] == 0, "Start paused consumed a tick")
    marker = s.run_dir(key) / "started"
    worker = marker.read_bytes()
    first = check_snapshot(s, key, frozen)
    require(api.inspect(owners[0]) == edited and api.inspect(owners[1]) == clean,
            "Submission saved the project or changed the wrong designer")
    newer = update(api, edited, 0.75)
    refused(s, request(edited), "revision_conflict")
    check_origin(s.find(key), frozen)
    if observer:
        observer.detach(newer, key, frozen)

    # A clean designer and the published exercise should produce the same
    # numbers while remaining distinct experiments with separate provenance.
    second = request(clean, paused=False)
    other = s.api(second)["id"]
    published = s.api(submit())["id"]
    variants = {key: frozen, other: source(second, False)}
    all_ids = {failed, key, other, published}
    require(len(all_ids) == 4 and s.find(other)["state"] == "queued"
            and s.find(published)["state"] == "queued", "Unexpected worker or duplicate run")
    check_origin(s.find(other), variants[other])
    clean_inputs = check_snapshot(s, other, variants[other])
    require(first[1] != clean_inputs[1], "Different live amplitudes shared a model digest")
    require(api.inspect(owners[0]) == newer and api.inspect(owners[1]) == clean,
            "A calculation modified its source")
    for proc, _ in known.values():
        require(proc.poll() is None, "A designer terminated unexpectedly")
        stop(proc)
    until(lambda: all(v == "disconnected" for v in instances_reply(s, known).values()), 15)
    require(snapshot(*folders, copies) == initial and not any(copies.iterdir()),
            "Background submission wrote to a designer project")
    for folder in folders:
        folder.rename(folder.with_name("detached"))
    stop(s.manager)
    s.api(status=503)
    s.start_manager()
    if observer:
        observer.replay(key, frozen)
    for body, run in ((message, key), (second, other)):
        require(s.api(body) == {"ok": True, "id": run}, "Repeated delivery lost original run")
    refused(s, dict(message, paused=False), "command_conflict")
    refused(s, dict(message, amplitude=0.75), "command_conflict")
    refused(s, dict(message, amplitude=math.nextafter(0.5, 1)), "command_conflict")
    refused(s, request(newer), "instance_unavailable")
    require(s.wait(key, "paused")["ticks"] == 0 and marker.read_bytes() == worker
            and not (s.run_dir(other) / "started").exists(), "Recovery replaced the worker or lost the queue")

    # The next worker starts from the immutable inputs after both user
    # interfaces and all paths to the original projects are gone.
    s.api(command("resume", id=key))
    stop(s.web)
    require(not (s.run_dir(other) / "started").exists(), "Second worker started while the portal was live")
    until((s.run_dir(published) / "receipt.json").is_file, 55)
    s.start_web()
    changed = measure(s, key, frozen)
    unchanged = measure(s, other, variants[other])
    require(check_snapshot(s, key, frozen) == first and check_snapshot(s, other, variants[other]) == clean_inputs,
            "A later edit, replay or calculation changed earlier inputs")
    paper = s.wait(published, "completed")
    published_inputs = read(s.run_dir(published) / "request.json")["initial"]
    require(paper["experiment"] == PAPER and "source" not in paper
            and published_inputs["experiment"] == PAPER and "source" not in published_inputs
            and published_inputs["publication"] == "neuron:publication:2022",
            "Published exercise lost its distinct identity")
    reference = s.verify(published)
    require(changed["sha256"] != unchanged["sha256"] == reference["sha256"],
            "Incorrect correspondence between numerical traces")
    if observer:
        observer.results(variants)
    replay = s.api(message)
    require(replay == {"ok": True, "id": key}, f"Replay returned {replay}, expected run {key}")
    marker_after = marker.read_bytes()
    require(marker_after == worker, f"Replay replaced the worker for {key}: {worker!r} -> {marker_after!r}")
    listed = sorted(row["id"] for row in s.api()["runs"])
    require(listed == sorted(all_ids), f"Queue holds {listed}, expected {sorted(all_ids)}")
    entries = set()
    for path in (s.home / "runs").iterdir():
        require(path.is_dir() and path.resolve() == path, f"Unexpected run root entry {path.name}")
        if path.name == "RTlibs":
            # UStorage::InitRTlibs creates this sibling on some platforms.
            require(not any(path.iterdir()), "Unexpected runtime library in the isolated workspace")
        else:
            entries.add(path.name)
    require(entries == all_ids, f"Run root extra {sorted(entries - all_ids)}, missing {sorted(all_ids - entries)}")
    require({p.name: sha(p) for p in s.project.iterdir()} == s.before and not any(copies.iterdir()),
            "Published project changed or a copy was saved")
    return {"edited": changed, "clean": unchanged, "published": reference,
            "delay": "rejected before enqueue", "gain": "failed before first tick"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        setattr(args, name, getattr(args, name).resolve(strict=True))
    require(b"NMSDK_PORTAL_COPIES" in args.gui.read_bytes(), "GUI lacks isolated copy support")
    files = fig5(args.project)
    with tempfile.TemporaryDirectory(prefix="nm-bg-") as root, ExitStack() as stack:
        report = exercise(args, stack, Path(root).resolve(), files)
    require(fig5(args.project) == files, "Original Fig5 inputs changed")
    checks = ["same names", "invalid amplitude", "invalid envelope", "wrong PID", "wrong project",
              "wrong channel", "stale revision", "amplitude mismatch", "unsupported delay",
              "neuron gain fingerprint mismatch", "time limit", "snapshot failure", "lost reply",
              "pause at zero", "snapshot digests", "live XML", "no implicit save", "subsequent edit",
              "dispatcher restart", "same worker", "command replay", "command conflict", "absent owner",
              "queued without interfaces", "native neuron outputs", "3200 ticks", "two eight-tick pulses", "independent publication"]
    if args.browser:
        checks += ["blocked draft", "cancel confirmation", "storage rejection unlocks queue", "explicit retry", "result provenance",
                   "course progress unchanged"]
    print(json.dumps(dict(report, status="passed", browser=args.browser, gui_sha256=sha(args.gui),
                          checks=checks), indent=2))


if __name__ == "__main__":
    main()
