"""Verify the C++ compute service, explicit dispatcher selection and browser boundary."""
import argparse
import base64
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import json
from pathlib import Path
import shutil
import socket
import subprocess
from tempfile import TemporaryDirectory
import urllib.error
import urllib.request
from uuid import UUID

from dispatch_integration import Session, require, sha, stop
from network_transport import provision

NAMES = ("Interface.xml", "Model_00.xml", "Parameters_00.xml", "README.md", "project.ini")
CLASSES = ("NArticleNeuron", "NPGenerator", "UStatisticDoubleMatrix")
TITLES = {"win": "Проект 01", "partial": "Без компонента", "absent": "Недоступный"}


def export(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return path


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def identity(folder, name):
    return {"authority": str(folder/"ca.pem"), "certificate": str(folder/(name+".pem")),
            "key": str(folder/(name+".key"))}


def project_id(folder):
    files = {f: base64.b64encode((folder/f).read_bytes().replace(b"\r\n", b"\n")).decode() for f in NAMES}
    return digest(dict(version=1, experiment="project:variant:Fig5Segments", files=files,
                       classes=CLASSES, frequencyHz=8000, ticks=3200, allowedNs=[2, 3]))


def call(s, query=None, status=200):
    headers = {"X-NeuroModeler": "portal", "Origin": s.url.rstrip("/")}
    body = None
    if query is not None:
        headers["Content-Type"] = "application/json"
        body = query if isinstance(query, bytes) else json.dumps(query).encode()
    message = urllib.request.Request(s.url+"api/servers", data=body, headers=headers)
    try:
        result = s.http.open(message, timeout=25)
    except urllib.error.HTTPError as error:
        result = error
    with result:
        raw = result.read()
        require(result.code == status, f"Expected HTTP {status}, got {result.code}: {raw[:400]!r}")
        if status != 400:
            answer = json.loads(raw)
            require(answer["ok"] == (status == 200), "Contradictory status")
            return answer


def check(report, server, engine, project, member="151", machine="31", missing=(), *, archived=False):
    classes = {name: name not in missing for name in CLASSES}
    profile = dict(version=1, engineSha256=engine, classes=classes, qt=report["qt"], platform=report["platform"])
    profile_id = digest(profile)
    store = {} if archived else {"workspaceId": report["workspaceId"]}
    if not archived:
        key = UUID(store["workspaceId"])
        require(str(key) == store["workspaceId"] and key.int, "Invalid workspace identifier")
    binding = digest(dict(project=project, profile=profile_id, machine=machine, member=member, server=server, **store))
    expected = dict(ok=True, member=member, machine=machine, server=server, compatible=not missing,
                    missing=list(missing), profileSha256=profile_id, engineSha256=engine,
                    projectSha256=project, binding=binding, qt=report["qt"], platform=report["platform"], **store)
    require(report == expected, f"Wrong project or build: {report}")


@contextmanager
def service(session, args, folder, keys, pins, engine, machine="31"):
    folder.mkdir()
    project, workspace = folder/"Fig5", folder/"workspace"
    workspace.mkdir()
    project.mkdir()
    for name in NAMES:
        body = (session.project/name).read_bytes().replace(b"\r\n", b"\n")
        (project/name).write_bytes(body)
    settings = dict(version=1, machine=machine, address="127.0.0.1", port=0, identity=identity(keys, "server"),
                    members=[dict(certificateSha256=pins[name], member=member)
                             for name, member in [("member", "151"), ("colleague", "152")]])
    config = export(folder/"service.json", settings)
    proc, answer = session.start([args.compute, "--workspace", workspace, "--console", engine,
                                  "--config", config, "--fig5", project])
    try:
        ready, number = answer.split()
        require(ready == "READY" and 0 < int(number) < 65536, answer)
        yield dict(address="127.0.0.1", port=int(number), machine=machine, member="151",
                   engineSha256=sha(engine), certificateSha256=pins["server"])
    finally:
        stop(proc)


def inspect(s, name, status=200):
    return call(s, {"action": "inspectServer", "server": name}, status)


def integrated(args, base, output):
    result = {}
    keys = base/"certificates"
    keys.mkdir()
    pins = provision(args.openssl, keys)
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    project = project_id(session.project)
    with ExitStack() as stack:
        full = stack.enter_context(service(session, args, base/"normal", keys, pins, args.console))
        partial = stack.enter_context(service(session, args, base/"reduced", keys, pins, args.partial, "32"))
        # Reserve a loopback port without ever starting a listener.
        absent = stack.enter_context(socket.socket())
        absent.bind(("127.0.0.1", 0))
        choices = {"win": full, "partial": partial, "absent": dict(full, port=absent.getsockname()[1])}
        config = base/"client.json"

        def connect(items, name="member", invalid=False):
            stop(session.manager)
            payload = dict(version=1, identity=identity(keys, name), servers=[
                dict(peer, id=key, title=TITLES[key]) for key, peer in items.items()])
            export(config, payload)
            if invalid:
                run = subprocess.run(session.manager_args, env=session.env, cwd=base,
                                     capture_output=True, timeout=15)
                require(run.returncode == 1 and b"compute server configuration" in run.stderr, "Bad configuration accepted")
            else:
                session.start_manager()

        stack.callback(session.close)
        session.start_manager()
        session.start_web()
        require(call(session) == dict(ok=True, servers=[]), "Servers enabled without configuration")
        require(inspect(session, "win", 409)["error"] == "unknown_server", "Unexpected server")
        stop(session.manager)
        session.manager_args += ["--servers", config]
        connect({"win": dict(full, port=65536)}, invalid=True)
        connect({"win": dict(full, address="0.0.0.0")}, invalid=True)
        connect(choices)
        require(call(session) == dict(ok=True, servers=[dict(id=k, title=t) for k, t in TITLES.items()]),
                "Unexpected server disclosure")
        for payload in ({"action":"listServers"}, {"action":"inspectServer","server":"127.0.0.1"},
                        {"action":"inspectServer","server":"win","member":"152"},
                        b'{"action":"inspectServer","server":"win","server":"partial"}'):
            call(session, payload, 400)
        for label, peer, missing in (("win", full, []), ("partial", partial, ["NArticleNeuron"])):
            result[label] = inspect(session, label)
            check(result[label], label, peer["engineSha256"], project, machine=peer["machine"], missing=missing)
        for label in ("absent", "other"):
            result[label] = inspect(session, label, 409)["error"]
        require(result["absent"] == "server_unavailable" and result["other"] == "unknown_server", result)
        for root in (session.project, base/"normal/Fig5"):
            item = root/"Model_00.xml"
            before = item.read_bytes()
            try:
                item.write_bytes(before+b" ")
                require(inspect(session, "win", 409)["error"] == "project_changed", "Source mutation accepted")
            finally:
                item.write_bytes(before)
        require(result["win"] == inspect(session, "win"), "Inspection unstable")
        for name in ("win","partial"):
            item = call(session, {"action":"courseServer", "server":name})
            require(item.pop("externalAddress") is False and item == inspect(session,name),
                    "A local network service cannot establish second-machine use")
        call(session, {"action":"courseServer", "server":"win", "externalAddress":True}, 400)
        require(call(session, {"action":"courseServer", "server":"other"}, 409)["error"] == "unknown_server",
                "Unknown course server accepted")
        for key, value, reason in (("certificateSha256", pins["other"], "server_identity"),
                                   ("engineSha256", sha(args.partial), "server_changed"),
                                   ("machine", "32", "server_changed"), ("member", "152", "access_denied")):
            connect({"win": dict(full, **{key: value})})
            require(inspect(session, "win", 409)["error"] == reason, f"Wrong acceptance for {key}")
        connect({"win": full}, "unknown")
        outsider = inspect(session, "win", 409)
        require(outsider["error"] in ("server_unavailable", "invalid_server_reply", "server_identity"), outsider)
        result["unlisted"] = outsider["error"]
        connect(choices)
        if args.browser:
            from playwright.sync_api import sync_playwright
            from browser_network import exercise
            with sync_playwright() as pw:
                for browser in args.browser:
                    proc = getattr(pw, browser).launch()
                    try:
                        result[browser] = exercise(proc.new_page(), session.url, output)
                    finally:
                        proc.close()
        require(session.api()["runs"] == [], "Preflight created a local job")
        require({p.name: sha(p) for p in session.project.iterdir()} == session.before, "Source changed")
        for folder in (base/"normal/workspace", base/"reduced/workspace"):
            require({p.name for p in folder.iterdir()} == {"compute.lock", "project-identity.json"}, "Unexpected submission")
    result["binaries"] = {name: sha(getattr(args, name)) for name in
                          ("console", "partial", "compute", "dispatcher", "portal")}
    result["status"] = "passed"
    return result


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "portal", "dispatcher", "console", "partial", "compute", "openssl"):
        parser.add_argument("--"+name, type=lambda s: Path(s).resolve(strict=True), required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"), action="append")
    parser.add_argument("--out", type=Path)
    return parser.parse_args()


if __name__ == "__main__":
    options_ = options()
    if options_.out:
        options_.out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="nm-selection-") as tmp:
        report = integrated(options_, Path(tmp), options_.out)
    if options_.out:
        export(options_.out/"inspection.json", report)
    print("Server selection passed", report["win"]["projectSha256"])
