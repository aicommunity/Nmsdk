"""Open private Fig5 copies from the portal alongside an independent Qt designer."""
import argparse
from contextlib import ExitStack
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import signal
import tempfile
import time
import urllib.error
import urllib.request
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import application_run
from designer_integration import Designer, valid_uuid, verify_state
from desktop_integration import environment, fig5, instances_reply, launch, private_runtime, uint64
from dispatch_integration import Session, command, read, require, sha, stop, until
from save_designer import FILES, after_write, operation, snapshot, update


class Detached:
    """Keep the original OS handle. Never send a signal by PID or executable name."""

    def __init__(self, pid, executable):
        require(uint64(pid) and 1 < int(pid) < 2**32, "Invalid detached PID")
        self.pid = int(pid)
        if os.name == "nt":
            import _winapi
            import ctypes
            # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_TERMINATE
            handle = _winapi.OpenProcess(0x101001, False, self.pid)
            self.release = lambda: _winapi.CloseHandle(handle)
            self.exited = lambda: _winapi.WaitForSingleObject(handle, 0) == 0
            self.finish = lambda: _winapi.TerminateProcess(handle, 1)

            def image():
                name = ctypes.create_unicode_buffer(32768)
                length = ctypes.c_uint(len(name))
                kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                if not kernel.QueryFullProcessImageNameW(ctypes.c_void_p(handle), 0, name,
                                                         ctypes.byref(length)):
                    raise ctypes.WinError(ctypes.get_last_error())
                return Path(name.value)
        else:
            import select
            handle = os.pidfd_open(self.pid)
            self.release = lambda: os.close(handle)
            self.exited = lambda: bool(select.select([handle], [], [], 0)[0])
            self.finish = lambda: signal.pidfd_send_signal(handle, signal.SIGTERM)
            self.kill = lambda: signal.pidfd_send_signal(handle, signal.SIGKILL)

            def image():
                return Path(f"/proc/{self.pid}/exe")

        try:
            require(image().resolve(strict=True) == executable and not self.exited(),
                    "Detached PID does not belong to this test's private GUI")
        except BaseException:
            self.release()
            raise
        self.closed = False

    def poll(self):
        return 0 if self.closed or self.exited() else None

    def close(self):
        if self.closed:
            return
        try:
            if not self.exited():
                self.finish()
                try:
                    until(self.exited, 8)
                except TimeoutError:
                    if os.name == "nt":
                        raise
                    self.kill()
                    until(self.exited, 5)
        finally:
            self.release()
            self.closed = True


def cleanup(processes, root, exe, instances, existing):
    # A browser assertion can fail after startDetached but before we see ready.
    # Read only our temporary receipts and QLockFile markers. Even if the PID
    # was never persisted, the detached executable has a unique private path.
    with ExitStack() as stack:
        for proc in processes.values():
            stack.callback(proc.close)
        receipts = list(root.glob("*/status.json"))
        markers = (p for p in instances.glob("*.lock") if p.stem != existing)
        for path in [*receipts, *markers]:
            try:
                if path.suffix == ".lock":
                    with path.open("rb") as stream:
                        pid = stream.readline(32).strip().decode("ascii")
                else:
                    record = read(path)
                    if not isinstance(record, dict) or record.get("command") != path.parent.name:
                        continue
                    pid = record.get("pid")
                if uint64(pid) and pid not in processes:
                    processes[pid] = Detached(pid, exe)
                    stack.callback(processes[pid].close)
            except (OSError, ValueError):
                continue  # Malformed receipt, exited or not our private image.


def headers(session):
    return {"Origin": session.url.rstrip("/"), "X-NeuroModeler": "portal",
            "Content-Type": "application/json"}


def post(session, body, *, status=200, error=None, omit=None):
    fields = headers(session)
    if omit:
        del fields[omit]
    request = urllib.request.Request(session.url + "api/instances", json.dumps(body).encode(), fields)
    try:
        response = session.http.open(request, timeout=10)
    except urllib.error.HTTPError as failure:
        response = failure
    with response:
        if error == "invalid_source" and body["action"] == "openStatus" and response.code == 200:
            pending = json.load(response)
            require(pending == {"command": body["command"], "phase": "starting", "ok": True},
                    "Invalid source was accepted for use")
            return pending
        if response.code != status:
            raise ValueError(f"{body['action']} expected HTTP {status}, got "
                             f"{response.code}: {response.read(160)!r}")
        if status in (400, 403):
            return
        require(response.headers.get_content_type() == "application/json", "Not an opening reply")
        data = json.load(response)
    if error:
        require(data == {"ok": False, "error": error} and data["ok"] is False,
                f"Expected {error}, received {data}")
        return
    phase = data["phase"]
    expected = {"command": body["command"], "phase": phase, "ok": True}
    require(phase in ("starting", "ready", "unconfirmed"), f"Unexpected opening phase {phase}")
    if phase == "ready":
        require(uint64(data["id"]) and uint64(data["pid"]), "Invalid GUI address")
        expected.update(id=data["id"], pid=data["pid"])
    require(data == expected and data["ok"] is True, "Unexpected or private opening fields")
    return data


def status(body):
    return dict(body, action="openStatus")


def open_http(session, root, lose_reply):
    body = command("openFig5")
    if lose_reply:
        address = urlsplit(session.url)
        connection = http.client.HTTPConnection(address.hostname, address.port, timeout=10)
        try:
            connection.request("POST", "/api/instances", json.dumps(body).encode(), headers(session))
            receipt = root / body["command"] / "status.json"
            until(lambda: receipt.is_file() and read(receipt)["pid"], 15)
        finally:
            connection.close()  # No response consumed. Recover by reading only.
    else:
        require(post(session, body)["phase"] == "starting", "Missing initial opening phase")
        require(post(session, body)["phase"] in ("starting", "ready"), "Duplicate opening lost its reservation")

    def ready():
        reply = post(session, status(body))
        require(reply["phase"] != "unconfirmed", "No confirmed designer for the new copy")
        return reply if reply["phase"] == "ready" else None
    return body, until(ready, 25)


def refusals(session, exe, root):
    body = command("openFig5")
    post(session, body, status=409, error="gui_disabled")
    stop(session.manager)
    session.manager_args += ["--gui", exe]
    session.start_manager()
    post(session, status(body), status=409, error="open_missing")
    for field in ("Origin", "X-NeuroModeler"):
        post(session, body, status=403, omit=field)
    for invalid in (dict(body, path="Fig5"), dict(body, arguments=[]), dict(body, command=""),
                    dict(status(body), pid="1"), dict(body, command="00000000-0000-0000-0000-000000000000")):
        post(session, invalid, status=400)
    require(not (root / body["command"]).exists(), "Rejected or read-only request started a GUI")
    source = session.project / "Parameters_00.xml"
    original = source.read_bytes()
    try:
        source.write_bytes(original + b"\n")
        require(post(session, body)["phase"] == "starting", "Preparation was not queued")
        until(lambda: post(session, status(body), status=409, error="invalid_source") is None, 15)
    finally:
        source.write_bytes(original)
    folder = root / body["command"]
    record = read(folder / "status.json")
    require(record["error"] == "invalid_source" and record["pid"] == "" and not (folder / "Fig5").exists(),
            "Invalid source created a GUI or a project")
    for message in (status(body), body):
        post(session, message, status=409, error="invalid_source")
    require(read(folder / "status.json") == record, "A failed opening was retried after source repair")
    (folder / "status.json").write_bytes(b"{}")
    for message in (status(body), body):
        post(session, message, status=409, error="storage_failed")
    require((folder / "status.json").read_bytes() == b"{}" and not (folder / "Fig5").exists(),
            "An unusable receipt was replaced with a fresh opening")
    return folder


def check_copy(folder, ready, files):
    receipt = read(folder / "status.json")
    require(receipt["version"] == 1 and receipt["command"] == ready["command"]
            and receipt["error"] == "" and receipt["pid"] == ready["pid"]
            and valid_uuid(receipt["opening"]) and receipt["opening"] != ready["command"],
            "Opening receipt differs from the confirmed process")
    profile, project = folder / "Profile", folder / "Fig5"
    require(profile.resolve() == profile and project.resolve() == project, "Redirected GUI data")
    require(b"IgnoreLegacy=true" in (profile / "ui.ini").read_bytes(), "Missing private Qt settings")
    ini = (profile / "NeuroModeler.ini").read_bytes().splitlines()
    for key in ("AutoexecLastProjectFlag", "AutoStartProjectFlag", "ExitAfterCalcFlag",
                "HideAdminForm", "StartMinimized", "AutostartServer"):
        require(f"{key}=0".encode() in ini, f"Unexpected private setting {key}")
    require(set(snapshot(project)) == {project / name for name in files} and fig5(project) == files,
            "Designer did not open a clean five-file copy")
    return receipt


def file_hashes(projects):
    # Only public file names. Cache files, logs and the dispatcher's sentinel
    # are tested separately and never form part of a save receipt.
    return {role: {name: sha(folder / name) for _, name in FILES if (folder / name).is_file()}
            for role, folder in projects.items()}


def verify_save(receipt, request, changed, project):
    digest = hashlib.sha256()
    require(set(snapshot(project)) == {project / name for _, name in FILES},
            "Expected seven documents after the first save")
    for role, name in FILES:
        digest.update(f"{role}:{sha(project / name)}\n".encode("ascii"))
    for name in ("Model_00.xml", "Parameters_00.xml"):
        cells = ElementTree.parse(project / name).findall("./Model/Components/PGenerator/Parameters/Amplitude")
        require(len(cells) == 1 and float(cells[0].text) == 0.5, f"Wrong saved amplitude in {name}")
    expected = dict(request, ok=True, version=1, operation="save", destination="original",
                    files=len(FILES), sha256=digest.hexdigest(), channels=changed["channels"], replayed=False)
    del expected["action"]
    require(receipt == expected and receipt["replayed"] is False, "Wrong save receipt for the first copy")


def calculate(api, clean, existing, runs, exe, data):
    require(not any(runs.iterdir()) and application_run.current(api, clean) is None,
            "Designer began a calculation without confirmation")
    start = application_run.start(clean)
    paused = application_run.checked(api.post(start), clean, start)
    binding = application_run.prepared(runs, paused, clean, "browser", exe)
    resume = application_run.control(paused, "applicationResume")
    running = application_run.checked(api.post(resume), clean, resume)
    application_run.advance(paused, running, "browser", "running")
    completed, _ = application_run.wait_completed(api, clean, running)
    result = application_run.finished(runs, completed, binding, data)
    require({path.name for path in runs.iterdir()} == {"identity.json", completed["runId"]}
            and not api.session.api()["runs"] and api.inspect(existing["id"]) == existing
            and application_run.current(api, existing) is None, "Calculation affected a different designer")
    return dict(start=paused, final=completed, result=result)


def portable_settings(path):
    # Keep the byte-for-byte receipt valid or omit this file entirely. Never
    # export per-user preferences, opaque profiles or absolute path settings.
    text = unquote(path.read_bytes().decode("utf-8-sig", errors="replace")).casefold()
    return not re.search(r'[a-z]:[\\/]|(?:^|[\s="(])[~/]|=\\\\|file:|profile|username|'
                         r'ignorelegacy|@variant|\x00|\ufffd', text)


def export(out, project, runs, evidence):
    run = runs / evidence["experiment"]["final"]["runId"]
    allowed = {"request.json", "receipt.json", "inputs.json", "snapshot/Model_00.xml",
               "snapshot/Parameters_00.xml", "output/trace.bin", "output/manifest.json"}
    documents = snapshot(run)
    require({path.relative_to(run).as_posix() for path in documents} == allowed,
            "Unexpected files in the application experiment")
    for path, (digest, _, _) in documents.items():
        target = out / "calculation" / path.relative_to(run)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        require(sha(target) == digest, "Changed experiment export")
    saved = out / "saved"
    saved.mkdir()
    for _, name in FILES:
        path = project / name
        if name == "settings.qt" and not portable_settings(path):
            continue
        shutil.copyfile(path, saved / name)
        require(sha(saved / name) == evidence["files"]["after"]["first"][name],
                f"Changed saved document {name}")


def exercise(args, base, stack, files):
    instances, home = base / "instances", base / "manager"
    for path in (instances, base / "ipc"):
        path.mkdir(mode=0o700)
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    session.env = environment(home, instances)
    runs = home / "ApplicationRuns"
    runs.mkdir(mode=0o700)
    session.env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_PORTAL_APPLICATION_RUNS=str(runs))
    exe = private_runtime(args.gui, home)
    require(b"NMSDK_PORTAL_APPLICATION_RUNS" in exe.read_bytes(), "GUI lacks isolated result storage")
    ini = exe.with_name("NeuroModeler.ini")
    hostile = ini.read_bytes().replace(b"AutoexecLastProjectFlag=0", b"AutoexecLastProjectFlag=1")
    hostile = hostile.replace(b"AutoStartProjectFlag=0", b"AutoStartProjectFlag=1\nExitAfterCalcFlag=1\n"
                              b"CalcTimeIntervalSec=0.001\nHideAdminForm=1\nStartMinimized=1")
    ini.write_bytes(hostile)
    root = session.home / "designers"
    known, processes = {}, {}
    existing = launch(stack, args.gui, instances, files, known,
                      application_runs=base / "desktop-01" / "ApplicationRuns")
    stack.callback(cleanup, processes, root, exe, instances, existing)
    stack.callback(session.close)
    session.start_manager()
    session.start_web()
    api = Designer(session, known)
    api.online()
    original = api.inspect(existing)
    verify_state(original, 1, False)
    untouched = base / "desktop-01" / "Fig5"
    original_files = snapshot(untouched)
    refused = refusals(session, exe, root)
    api.online()

    openings = []
    with ExitStack() as ui:
        browser = None
        if args.browser:
            from open_browser import OpenBrowser
            browser = OpenBrowser(ui, args, session)
        for first in (True, False):
            body, ready = browser.open(lose_reply=first) if browser else open_http(session, root, first)
            key, pid = ready["id"], ready["pid"]
            require(body == {"action": "openFig5", "command": ready["command"]}
                    and valid_uuid(body["command"]) and key not in known
                    and all(str(proc.pid) != pid for proc, _ in known.values()), "Reused designer identity")
            processes[pid] = Detached(pid, exe)
            known[key] = (processes[pid], "designer")
            api.online()
            require(post(session, status(body)) == ready, "Opening address changed after confirmation")
            folder = root / body["command"]
            record = check_copy(folder, ready, files)
            state = api.inspect(key)
            verify_state(state, 1, False)
            if browser:
                require(browser.choose(ready) == state, "Browser selected the wrong designer")
            openings.append((body, ready, state, folder, record))
        if browser:
            browser.check()

    (first, address, state, folder, receipt), (second, other, peer, sibling, receipt2) = openings
    require({refused, folder, sibling} == set(root.iterdir()) and receipt["opening"] != receipt2["opening"],
            "Missing, duplicate or ambiguous opening")
    require(len({item["project"] for item in (original, state, peer)}) == 3 and
            len({item["channels"][0]["channel"] for item in (original, state, peer)}) == 3,
            "Independent copies share project or channel identities")
    project, protected = folder / "Fig5", sibling / "Fig5"
    projects = dict(source=args.project, existing=untouched, first=project, second=protected)
    keys = dict(existing=existing, first=address["id"], second=other["id"])
    before_states = {name: api.inspect(key) for name, key in keys.items()}
    require(before_states == dict(existing=original, first=state, second=peer), "Opening changed another GUI")
    before_files = file_hashes(projects)
    require(all(row == before_files["source"] and set(row) == set(files) for row in before_files.values()),
            "File hashes differ from the approved original")
    previous = snapshot(protected)
    before = snapshot(project)
    changed = update(api, state, 0.5)
    require(snapshot(project) == before, "An unsaved edit wrote to disk")
    save = operation(changed, "save")
    confirmation = api.post(save)
    verify_save(confirmation, save, changed, project)
    clean = after_write(api, changed, False)
    saved = snapshot(project)
    stop(session.manager)
    session.api(status=503)
    session.start_manager()
    api.online()
    for body, ready, _, directory, record in openings:
        require(post(session, status(body)) == ready and post(session, body) == ready
                and read(directory / "status.json") == record, "Restart or replay repeated an opening")
    after_states = {name: api.inspect(key) for name, key in keys.items()}
    require(after_states == dict(before_states, first=clean), "Unexpected live state after dispatcher restart")
    after_files = file_hashes(projects)
    require(all(after_files[name] == before_files[name] for name in ("source", "existing", "second")),
            "The original or an unrelated project was modified")
    require(snapshot(project) == saved and snapshot(protected) == previous
            and snapshot(untouched) == original_files, "Opening or save changed another project")

    # A closed window ceases to be a destination, even when two other windows
    # still have the same title. A replay must not silently launch another copy.
    processes[other["pid"]].close()

    def gone():
        response = post(session, status(second))
        require(response["phase"] != "ready", "Closed GUI still reported as ready")
        if response["phase"] == "unconfirmed":
            return response
        time.sleep(0.35)
    unconfirmed = until(gone, 25)
    replay = post(session, second)
    require(replay == unconfirmed and read(sibling / "status.json") == receipt2,
            "Closed designer was relaunched")
    survivor = post(session, first)
    require(survivor == address, "Surviving designer lost its address")

    def disconnected():
        states = instances_reply(session, known)
        return (states.get(other["id"]) in (None, "disconnected") and
                states.get(address["id"]) == "online" and states.get(existing) == "online")
    until(disconnected, 10)
    require(b"Offscreen=true" in (home / "ui-test.ini").read_bytes()
            and ini.read_bytes() == hostile and not list(exe.parent.glob("*.projecthist")),
            "GUI used the runtime as a writable profile")
    require(session.api()["runs"] == [] and {p.name: sha(p) for p in session.project.iterdir()} == session.before,
            "Opening queued an experiment or changed the source")
    require(snapshot(project) == saved and snapshot(protected) == previous
            and snapshot(untouched) == original_files, "Replay overwrote a project")
    evidence = dict(before=before_states, edited=changed, save=confirmation, after=after_states,
                    closed=dict(status=unconfirmed, replay=replay, survivor=survivor),
                    files=dict(before=before_files, after=after_files))
    evidence["experiment"] = calculate(api, clean, original, runs, exe, args.portal.parent / "data")
    require(file_hashes(projects) == after_files and snapshot(untouched) == original_files
            and snapshot(protected) == previous and not any((untouched.parent / "ApplicationRuns").iterdir()),
            "The application experiment changed a project or ran in the pre-existing designer")
    if args.out:
        export(args.out, project, runs, evidence)
    return [address, other], evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in ("portal", "dispatcher", "console", "gui", "project"):
        setattr(args, name, getattr(args, name).resolve(strict=True))
    require(os.name == "nt" or (hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal")
                                and Path("/proc/self/exe").is_file()), "Native process handles required")
    if args.out and not args.browser:
        args.out.mkdir(parents=True, exist_ok=False)
    files = fig5(args.project)
    with tempfile.TemporaryDirectory(prefix="nm-o-") as directory, ExitStack() as stack:
        opened, evidence = exercise(args, Path(directory).resolve(), stack, files)
    require(fig5(args.project) == files, "Original Fig5 inputs changed")
    checks = ["GUI disabled", "strict request", "missing status", "invalid source and replay", "bad receipt",
              "pre-existing window", "lost reply", "two independent openings", "private profiles",
              "ignored autostart", "ready PID and instance", "five-file copies", "targeted edit",
              "seven-file save", "dispatcher restart", "idempotent replay", "closed copy unconfirmed",
              "other windows preserved", "original unchanged", "empty queue", "application run at 0.5",
              "3200 ticks and both neuron responses", "verified private result receipt"]
    if args.browser:
        checks += ["browser opening and recovery", "explicit browser selection",
                   "unreadable status after reload", "known address revalidated after unavailable status"]
    report = json.dumps({"status": "passed", "browser": args.browser, "gui_sha256": sha(args.gui),
                         "opened": opened, "checks": checks, "evidence": evidence}, indent=2)
    if args.out:
        (args.out / "open-designer.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
