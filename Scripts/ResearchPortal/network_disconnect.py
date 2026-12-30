"""Functional test for the dispatcher's response to a lost compute reply.

The loopback fixture owns both test credentials. It consumes one complete
authenticated request per connection, then closes without an application
reply. No worker is started. The real scheduler is tested by network_recovery.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import socket
import ssl
from tempfile import TemporaryDirectory

from dispatch_integration import Session, require, sha
import network_inspect as api
from network_shared import uid


def read_exact(stream, count):
    parts = []
    while count:
        data = stream.recv(count)
        require(data, "Unexpected end of test request")
        parts.append(data)
        count -= len(data)
    return b"".join(parts)


def consume(listener, ctx, pin, command, project, engine):
    client, _ = listener.accept()
    with client:
        client.settimeout(12)
        with ctx.wrap_socket(client, server_side=True) as stream:
            require(sha256(stream.getpeercert(binary_form=True)).hexdigest() == pin, "Wrong test principal")
            size = int.from_bytes(read_exact(stream, 4), "big")
            require(0 < size <= 512*1024, "Unexpected frame size")
            body = json.loads(read_exact(stream, size))
            require(api.digest(body.pop("project")) == project, "Changed model")
            require(body == dict(member="151", machine="31", version=1, engineSha256=engine, query=command),
                    "Unexpected request")
            # Deliberately omit the application reply. The client cannot
            # conclude whether the operation was committed on the server.
            return size


def trial(args, base):
    pins = api.provision(args.openssl, base)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_verify_locations(cafile=base/"ca.pem")
    context.load_cert_chain(base/"server.pem", base/"server.key")
    session = Session(base, args.portal, args.dispatcher, args.console, args.project)
    project, engine = api.project_id(session.project), sha(args.console)
    link = dict(server="win", binding="e"*64)
    first = dict(link, action="projectStart", command=uid(), ns=2, paused=True,
                 parentOwner="", parentRun="", parentReceiptSha256="")
    commands = [first, dict(link, action="projectLookup", command=first["command"])]
    commands.extend(dict(link, action="project"+action, id="11", owner="151", command=uid())
                    for action in ("Pause", "Resume", "Cancel"))
    results = []
    try:
        with socket.socket() as listener, ThreadPoolExecutor(max_workers=1) as pool:
            listener.bind(("127.0.0.1", 0))
            listener.listen(2)
            listener.settimeout(12)
            server = dict(id="win", title=api.TITLES["win"], address="127.0.0.1", port=listener.getsockname()[1],
                          machine="31", member="151", engineSha256=engine, certificateSha256=pins["server"])
            path = api.export(base/"client.json", dict(version=1, identity=api.identity(base, "member"), servers=[server]))
            session.manager_args += ["--servers", path]
            session.start_manager()
            session.start_web()
            for cmd in commands:
                received = pool.submit(consume, listener, context, pins["member"], cmd, project, engine)
                reply = api.call(session, cmd, 409)
                size = received.result(timeout=25)
                reason = reply["error"]
                if cmd["action"] == "projectLookup":
                    require(reason in ("server_unavailable", "invalid_server_reply"), reason)
                else:
                    require(reason == "outcome_unknown", reason)
                results.append(dict(action=cmd["action"], requestBytes=size, error=reason))
        offline = api.call(session, first, 409)["error"]
        require(offline == "server_unavailable" and not session.api()["runs"], "Unexpected local fallback")
    finally:
        session.close()
    return dict(status="passed", project=project, records=results, offline=offline, binaries=dict(
        dispatcher=sha(args.dispatcher), portal=sha(args.portal), console=engine))


if __name__ == "__main__":
    options = api.options()
    with TemporaryDirectory(prefix="nm-drop-") as directory:
        record = trial(options, Path(directory))
    if options.out:
        options.out.mkdir(parents=True, exist_ok=False)
        api.export(options.out/"lost-reply.json", record)
    print("Lost replies:", [r["error"] for r in record["records"]], "before delivery:", record["offline"])
