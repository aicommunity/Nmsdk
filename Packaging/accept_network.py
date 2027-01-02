"""Two-host acceptance worker for an approved local Full test medium. See Packaging/Network.md."""
from contextlib import ExitStack
from hashlib import sha256
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import argparse
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from accept_full import environment, extract
from launcher_pair import checked_setup
from layout import load, require, verify_tree
from native import TARGETS
import smoke
from dispatch_integration import Session, sha, stop
import network_inspect as api
import network_recovery as recovery
import network_shared as shared


def private_ip(value):
    """The two workers run on dedicated hosts, with a separate trusted control channel."""
    ip = IPv4Address(value)
    require(any(ip in IPv4Network(network) for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")),
            "Use the selected private LAN address")
    return str(ip)


def send(step, **values):
    print(json.dumps(dict(step=step, **values), separators=(",", ":")), flush=True)


def transfer_mode(args):
    if getattr(args, "nested", False):
        return "nested"
    return "files" if args.transfer else None


def snapshot_pin(mode):
    return (shared.NESTED_SNAPSHOTS if mode == "nested" else shared.SNAPSHOTS)[2]


def returned_copy(actor, row, result, mode):
    copy = actor.snapshot(row)
    # A valid snapshot of another layout is still not the requested transfer.
    pin = shared.snapshot_digest(copy)
    require(pin == snapshot_pin(mode), "Different returned Fig5 layout")
    report = dict(filesSha256=pin, checked=True,
                  received={name:sha256(body).hexdigest() for name,body in copy.items()})
    if mode == "nested":
        repeat = shared.check_copy(actor.s, copy, result)
        require(isinstance(repeat, dict) and repeat.get("rows") == row["ticks"] == 3200 and repeat.get("columns") == 9
                and repeat.get("trace") == sha256(result).hexdigest() == shared.TRACES[2]
                and repeat.get("unchanged") is True and repeat.get("maxError") == 0 and repeat.get("errors") == [0]*9,
                "Returned Fig5 calculation differs from the server")
        report["calculation"] = repeat
    else:
        shared.check_copy(actor.s, copy)
    return report


def receive(expected):
    # EOF, silence or an out-of-order frame must stop this worker and drain its own queue.
    lines = []
    thread = threading.Thread(target=lambda: lines.append(sys.stdin.buffer.readline(32769)), daemon=True)
    thread.start()
    thread.join(420)
    require(lines and lines[0].endswith(b"\n") and len(lines[0]) <= 32768, "Missing control frame")
    frame = json.loads(lines[0])
    require(frame.pop("step") == expected, "Unexpected test step")
    return frame


def tool(args, folder, *params):
    result = subprocess.run([args.openssl, *params], cwd=folder, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=20)
    require(result.returncode == 0, "Test certificate preparation failed")


def install(args, root):
    full = root / "Full"
    setup = extract(args.full, args.archive_sha256, args.target, full)
    info = checked_setup(args.target, full/"layout.json", args.approved, setup)
    require(info["scope"] == "local-test", "Use a numbered test build")
    win = os.name == "nt"
    require(args.target.startswith("win") == win, "Wrong platform")
    if not win:
        setup.chmod(0o700)
    app = root / "program"
    env = environment(root / "profile")
    for action, options in (("install", ["--mode", "full", "--medium", full, "--plan"]),
                            ("install", ["--mode", "full", "--medium", full, "--yes"]), ("check", [])):
        result = subprocess.run([setup, action, "--target", args.target, "--approved", args.approved,
                                 "--root", app, "--json", *options], cwd=root, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, timeout=180)
        require(not result.returncode, "Full "+action+" failed, code "+str(result.returncode))
        response = json.loads(result.stdout)
        require(response["ok"] and response["operation"] == action, "Setup status")
        if "--plan" in options:
            require(not app.exists(), "Preview created a directory")
    layout = load(full/"layout.json")
    count = sum(x["part"] == "base" for x in layout["files"].values())
    require(response["pin"] == args.approved and response["testPackage"] and not response["developer"]
            and response["files"] == count, "Wrong active edition")
    installed = app / "versions" / (args.approved+"b") / "program"
    verify_tree(layout, installed, False)
    data = root/"data"
    version = subprocess.run([setup, "--launch", "--root", app, "--data", data, "--target", args.target,
                              "--approved", args.approved, "--edition", "base", "console", "--", "--version"],
                             cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
    require(not version.returncode and version.stdout.strip()==("NeuroModelerConsole "+info["version"]).encode(),
            "Version of the execution copy")
    tree = data / "Runtime" / (args.approved+"b")
    platform, qt = TARGETS[args.target]
    gui = tree / "Bin/Platform" / platform
    portal = tree / "Portal" / platform
    ext = ".exe" if win else ""
    paths = {name.lower(): (gui if name=="Console" else portal) / ("NeuroModeler"+name+ext)
             for name in ("Console", "Compute", "Portal", "Dispatcher")}
    args.execs = SimpleNamespace(**paths, project=tree/smoke.SAMPLE, openssl=args.openssl)
    info.update(files=count, qt=qt, archive=args.archive_sha256,
                binaries={key:sha(path) for key,path in paths.items()}, project=api.project_id(args.execs.project))
    # Restrict the search to this installation and the platform directories. setup has already run.
    env["PATH"] = os.pathsep.join([str(gui), str(portal), env["PATH"]])
    if not win:
        env["LD_LIBRARY_PATH"] = os.pathsep.join(str(p/"lib") for p in (portal,gui))
    if args.openssl_config:
        require(args.openssl_config.is_absolute() and args.openssl_config.is_file(), "OpenSSL configuration")
        env["OPENSSL_CONF"] = str(args.openssl_config)
    os.environ.clear()
    os.environ.update(env)
    require(all(sha(f)==layout["files"][f.relative_to(tree).as_posix()]["sha256"]
                for f in [*paths.values(), *(args.execs.project/k for k in api.NAMES)]), "Runtime input mismatch")
    return info, layout, installed


def serve(args, root):
    keys = root / "keys"
    keys.mkdir(mode=0o700)
    pins = api.provision(args.openssl, keys, args.address)
    frame = receive("request")
    csr = frame["csr"]
    require(csr.startswith("-----BEGIN CERTIFICATE REQUEST-----") and len(csr)<2048, "Unexpected request")
    (keys/"client.csr").write_text(csr, encoding="ascii", newline="\n")
    (keys/"client.cnf").write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
                                  "extendedKeyUsage=clientAuth\n", encoding="ascii")
    tool(args, keys, "x509", "-req", "-in", "client.csr", "-days", "1", "-CA", "ca.pem",
         "-CAkey", "ca.key", "-set_serial", "11", "-extfile", "client.cnf", "-out", "client.pem")
    identity = (keys/"client.pem").read_text(encoding="ascii")
    pins["member"] = sha256(ssl.PEM_cert_to_DER_cert(identity)).hexdigest()
    store = root / "store"
    store.mkdir(mode=0o700)
    with ExitStack() as stack:
        service = recovery.Service(root, args.execs, keys, pins)
        service.settings["address"] = args.address
        service.settings["port"] = args.port
        service.settings["members"] = [dict(member="151", certificateSha256=pins["member"]),
                                      dict(member="152", certificateSha256=pins["colleague"])]
        stack.callback(recovery.drain, store)
        stack.callback(service.stop)
        def start():
            return dict(service.start(store), address=args.address)
        # A client behind the server clock must wait for new certificates to be valid.
        # Neither the clocks nor the normal TLS verification policy are changed.
        initial = start()
        service.settings["port"] = initial["port"]
        local = shared.Researcher(root, args.execs, initial, keys, "152", "colleague", stack)
        require(not local.rows(), "Compute must be ready with an empty project")
        print("Compute and local reference passed", file=sys.stderr, flush=True)
        send("ready", endpoint=initial, certificate=identity, authority=(keys/"ca.pem").read_text(encoding="ascii"),
             issued=time.time())
        run = receive("paused")["id"]
        require(re.fullmatch(r"[1-9][0-9]{0,19}", run), "Unexpected run id")
        folder = store / "owners/151/runs" / run
        def snapshot():
            pid = (folder/"worker.lock").read_bytes().splitlines()[0]
            require(pid.isdigit() and int(pid)>0 and (folder/"started").read_bytes()==pid+b"\n",
                    "Worker marker and lock disagree")
            if sys.platform=="linux":
                require((Path("/proc")/pid.decode("ascii")/"exe").resolve(strict=True)==args.execs.console,
                        "Wrong worker image")
            return {k:sha(folder/k) for k in ("worker.lock", "started", "request.json", "inputs.json", "submission.json")}
        paused = snapshot()
        service.stop()
        require(paused == snapshot(), "Stopping Compute disturbed the paused worker")
        send("offline")
        receive("disconnected")
        endpoint = start()
        require(paused == snapshot(), "Worker or submission was replaced")
        send("resume", endpoint=endpoint)
        row = receive("completed")["row"]
        require(row["owner"]=="151" and row["id"]==run and row["state"]=="completed" and row["ticks"]==3200
                and row["ns"]==2,
                "Invalid server result")
        files = shared.files(store, row)
        require(all(files[key]==paused[key] for key in ("request.json", "inputs.json", "submission.json")),
                "Different request or snapshot")
        for record in ("request.json", "receipt.json"):
            require(list(store.glob("owners/*/runs/*/"+record)) == [folder/record], "Duplicate run on server")
        match = sha(folder/"output/trace.bin")
        require(match == shared.TRACES[2], "Server trace differs from control")
        require(sha(folder/"started")==paused["started"], "Worker marker replaced")
        transfer = {}
        mode = transfer_mode(args)
        if mode:
            submission = load(folder/"submission.json")["submission"]
            require(submission["filesSha256"] == snapshot_pin(mode), "Wrong uploaded model in submission")
            transfer["filesSha256"] = submission["filesSha256"]
        return dict(**transfer, id=run, workerPreserved=True, submissionPreserved=True, trace=match, files=files,
                    marker=paused["started"], lock=paused["worker.lock"],
                    workspace=load(store/"project-identity.json")["workspaceId"])


def local_repeat(args, base, remote):
    base.mkdir()
    keys = base/"keys"
    keys.mkdir(mode=0o700)
    pins = api.provision(args.openssl, keys)
    session = Session(base, args.execs.portal, args.execs.dispatcher, args.execs.console, args.execs.project)
    with ExitStack() as stack:
        stack.callback(session.close)
        stack.callback(recovery.drain, base/"local/workspace")
        endpoint = stack.enter_context(api.service(session, args.execs, base/"local", keys, pins, args.execs.console))
        actor = shared.Researcher(base, args.execs, endpoint, keys, "151", "member", stack)
        require(not actor.rows(), "Local repeat must use a separate queue")
        row = actor.wait(actor.send(actor.start(2, False))["id"], "completed")
        trace = actor.result(row)
        require(trace == remote and row["ticks"] == 3200, "Local and remote results differ")
        shared.files(base/"local/workspace", row)
        profile = api.inspect(actor.s, "win")
        return dict(trace=sha256(trace).hexdigest(), id=row["id"], receipt=row["receiptSha256"],
                    workspace=profile["workspaceId"], engine=profile["engineSha256"])


def connect_client(args, root):
    keys = root/"keys"
    keys.mkdir(mode=0o700)
    tool(args, keys, "req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
         "-subj", "/CN=Test-pair", "-keyout", "member.key", "-out", "member.csr")
    send("request", csr=(keys/"member.csr").read_text(encoding="ascii"))
    ready = receive("ready")
    for field, name in (("authority", "ca.pem"), ("certificate", "member.pem")):
        (keys/name).write_text(ready[field], encoding="ascii", newline="\n")
    delay = max(0, ready["issued"] - time.time() + 2.0)
    require(delay <= 240, "Clock difference exceeds the trial window")
    time.sleep(delay)
    endpoint = ready["endpoint"]
    require(endpoint["address"] == args.address and (not args.port or endpoint["port"] == args.port),
            "Wrong selected server")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.load_verify_locations(cafile=str(keys/"ca.pem"))
    context.load_cert_chain(str(keys/"member.pem"), str(keys/"member.key"))
    with socket.create_connection((args.address, endpoint["port"]), timeout=12) as checked:
        with context.wrap_socket(checked, server_hostname=args.address) as link:
            require(sha256(link.getpeercert(binary_form=True)).hexdigest()==endpoint["certificateSha256"],
                    "Compute certificate mismatch")
            print("Direct TLS identity confirmed", file=sys.stderr, flush=True)
    return keys, endpoint


def client(args, root):
    keys, endpoint = connect_client(args, root)
    with ExitStack() as stack:
        def connect(name, pair):
            directory = root/name
            directory.mkdir()
            return shared.Researcher(directory, args.execs, pair, keys, "151", "member", stack)
        first = connect("first", endpoint)
        profile = api.inspect(first.s, "win")
        require(not first.rows(), "Use a fresh queue")
        request = first.start(2, True)
        mode = transfer_mode(args)
        if mode:
            request["transfer"] = mode
        run = first.send(request)["id"]
        paused = first.wait(run, "paused")
        require(paused["ticks"] == 0, "Unexpected partial calculation")
        send("paused", id=run)
        receive("offline")
        require(api.inspect(first.s, "win", 409)["error"] == "server_unavailable", "Unexpected offline response")
        first.send(first.lookup(request), "server_unavailable")
        stop(first.s.web)
        stop(first.s.manager)
        send("disconnected")
        resumed = receive("resume")["endpoint"]
        require(resumed == endpoint, "Changed server identity or address")
        actor = connect("again", resumed)
        require(api.inspect(actor.s, "win") == profile, "Changed workspace after reconnection")
        require(actor.send(actor.lookup(request))["id"] == actor.send(request)["id"] == run and
                actor.rows() == [paused], "Lost or duplicated run")
        resume = actor.control("Resume", paused)
        require(actor.send(resume)["id"] == run, "Wrong resume acknowledgement")
        row = actor.wait(run, "completed")
        result = actor.result(row)
        require(actor.send(resume)["id"] == run and actor.rows() == [row] and not actor.s.api()["runs"],
                "Unexpected extra work")
        transfer = returned_copy(actor, row, result, mode) if mode else {}
        send("completed", row=row)
    repeat = local_repeat(args, root/"repeat", result)
    require(repeat["workspace"]!=profile["workspaceId"] and repeat["id"]!=run and
            repeat["receipt"]!=row["receiptSha256"], "Local repeat is not independent")
    return dict(**transfer, id=run, project=profile["projectSha256"], profile=profile["profileSha256"],
                workspace=profile["workspaceId"], command=request["command"], resume=resume["command"],
                serverEngine=profile["engineSha256"], receipt=row["receiptSha256"], ticks=row["ticks"],
                trace=sha256(result).hexdigest(), local=repeat["trace"], repeat=repeat, columns=9, unavailable=True, commandsReused=True,
                waitedSeconds=round(delay, 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("serve", "client"))
    parser.add_argument("--address", type=private_ip, required=True)
    parser.add_argument("--port", type=int, default=0, help="Preselected service port or 0 for an ephemeral one")
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--transfer", action="store_true", help="Send and reopen a changed Fig5 copy")
    parser.add_argument("--nested", action="store_true", help="Transfer and run the nested Fig5 copy (implies --transfer)")
    for name in ("full", "scratch", "openssl"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--openssl-config", type=Path, help="Override the test process configuration only")
    parser.add_argument("--archive-sha256", required=True)
    parser.add_argument("--approved", required=True)
    args = parser.parse_args()
    require(args.port == 0 or 1024 <= args.port <= 65535, "Use a non-privileged service port")
    require(all(p.is_absolute() and p.resolve(strict=True)==p for p in (args.full, args.openssl, args.scratch)),
            "Use explicit local paths")
    require(args.scratch.is_dir() and not args.scratch.is_relative_to(HERE.parent), "Use separate scratch space")
    with TemporaryDirectory(prefix="nm-pair-", dir=args.scratch) as area:
        root = Path(area)
        info, layout, tree = install(args, root)
        send("installed", role=args.role, info=info)
        try:
            result = (serve if args.role == "serve" else client)(args, root)
            verify_tree(layout, tree, False)
            for name, pin in info["binaries"].items():
                require(sha(getattr(args.execs, name)) == pin, "Changed runtime")
            require(info["project"]==api.project_id(args.execs.project), "Changed runtime project")
            require(not list(root.rglob("worker.lock")), "Worker still active")
        finally:
            # The Windows process handle can signal before its executable image is unmapped.
            if os.name == "nt":
                time.sleep(1)
    send("done", role=args.role, report=result, released=not root.exists())


if __name__ == "__main__":
    main()
