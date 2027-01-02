"""Functional test for the dispatcher's response to a lost compute reply.

The loopback fixture owns both test credentials. It consumes one complete
authenticated request per connection. First it sends no reply. Then a real
worker computes Fig5 while the fixture interrupts acknowledgement and download.
"""
import base64
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import socket
import ssl
from tempfile import TemporaryDirectory

from dispatch_integration import Session, require, sha
import network_inspect as api
from network_recovery import Service, drain
from network_shared import Researcher, TRACES, uid


def read_exact(stream, count):
    parts = []
    while count:
        data = stream.recv(count)
        require(data, "Unexpected end of test request")
        parts.append(data)
        count -= len(data)
    return b"".join(parts)


def consume(listener, ctx, pin, command, project, engine, answer=None):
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
            if answer is not None:
                return answer(stream)
            # Deliberately omit the application reply. The client cannot
            # conclude whether the operation was committed on the server.
            return size


def interrupted(args, base, pins, session, exchange):
    """Use one real queue. The test endpoint only serves the four expected calls."""
    store = base/"queue"
    store.mkdir()
    with ExitStack() as stack:
        service = Service(base, args, base, pins)
        stack.callback(drain, store)
        stack.callback(service.stop)
        person = Researcher(base, args, service.start(store), base, "151", "member", stack)
        sends = []

        def step(command, cut=None):
            def answer(stream):
                # Submit the predetermined test action once, only after the
                # fixture has checked the whole request against it.
                data = person.send(command)
                body = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
                limit = len(body)-1 if cut == "last" else len(body)//2
                stream.sendall(len(body).to_bytes(4, "big") + body[:limit])
                if cut is None:
                    stream.sendall(body[limit:])
                return data, len(body), limit if cut else len(body)

            task = exchange(command, answer)
            actual = api.call(session, command, 409 if cut else 200)
            expected, total, sent = task.result(timeout=25)
            if cut:
                errors = ("outcome_unknown",) if cut == "last" else ("server_unavailable", "invalid_server_reply")
                require(actual.get("error") in errors and set(actual) == {"ok", "error"} and
                        (cut != "half" or sent > 150000), "Wrong response to an interrupted transfer")
            else:
                require(actual == expected, "Incomplete reply after recovery")
            sends.append(dict(action=command["action"], bodyBytes=total, sentBytes=sent,
                              outcome=actual.get("error", "accepted")))
            return expected

        start = person.start(2, False)
        accepted = step(start, "last")
        found = step(person.lookup(start))
        require(found == accepted, "Lookup did not recover accepted start")
        row = person.wait(found["id"], "completed")
        query = person.request("Result", id=row["id"], owner=row["owner"], receiptSha256=row["receiptSha256"])
        partial = step(query, "half")
        result = step(query)
        trace = base64.b64decode(result["trace"], validate=True)
        require(result == partial and result["id"] == found["id"] and result["owner"] == person.id and
                row["ticks"] == 3200 and len(trace) == 3200*9*8 and
                sha256(trace).hexdigest() == result["traceSha256"] == TRACES[2], "Changed trace after interruption")
        require(person.rows() == [row] and not session.api()["runs"] and not person.s.api()["runs"],
                "Unexpected duplicate or local run")
        return dict(run=found["id"], ticks=row["ticks"], traceSha256=TRACES[2], calls=sends,
                    compute=sha(args.compute))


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

            def exchange(cmd, answer=None):
                return pool.submit(consume, listener, context, pins["member"], cmd, project, engine, answer)

            for cmd in commands:
                received = exchange(cmd)
                reply = api.call(session, cmd, 409)
                size = received.result(timeout=25)
                reason = reply["error"]
                if cmd["action"] == "projectLookup":
                    require(reason in ("server_unavailable", "invalid_server_reply"), reason)
                else:
                    require(reason == "outcome_unknown", reason)
                results.append(dict(action=cmd["action"], requestBytes=size, error=reason))
            recovery = interrupted(args, base, pins, session, exchange)
        offline = api.call(session, first, 409)["error"]
        require(offline == "server_unavailable" and not session.api()["runs"], "Unexpected local fallback")
    finally:
        session.close()
    return dict(status="passed", project=project, records=results, offline=offline, interrupted=recovery, binaries=dict(
        dispatcher=sha(args.dispatcher), portal=sha(args.portal), console=engine))


if __name__ == "__main__":
    options = api.options()
    with TemporaryDirectory(prefix="nm-drop-") as directory:
        record = trial(options, Path(directory))
    if options.out:
        options.out.mkdir(parents=True, exist_ok=False)
        api.export(options.out/"lost-reply.json", record)
    print("Lost replies:", [r["error"] for r in record["records"]], "before delivery:", record["offline"])
