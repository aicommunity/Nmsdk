"""Two remote owners keep separate Fig5 workers across a single Compute restart."""
from contextlib import ExitStack
from hashlib import sha256
import json
import re
import ssl
import time

from accept_network import (api, connect_client, receive, recovery, require, send, sha,
                            shared, tool)
from coordinate_network import read_frame

MEMBERS = {"151": 2, "152": 3}


def serve_pair(args, root):
    keys = root/"keys"
    keys.mkdir(mode=0o700)
    pins = api.provision(args.openssl, keys, args.address)
    requests = receive("requests")["clients"]
    require(set(requests) == set(MEMBERS), "Expected two independent identities")
    (keys/"client.cnf").write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
                                  "extendedKeyUsage=clientAuth\n", encoding="ascii")
    certs = {}
    for member, csr in requests.items():
        require(csr.startswith("-----BEGIN CERTIFICATE REQUEST-----") and len(csr)<2048, "Unexpected request")
        (keys/"client.csr").write_text(csr, encoding="ascii", newline="\n")
        tool(args, keys, "x509", "-req", "-in", "client.csr", "-days", "1", "-CA", "ca.pem",
             "-CAkey", "ca.key", "-set_serial", member, "-extfile", "client.cnf", "-out", "client.pem")
        certs[member] = (keys/"client.pem").read_text(encoding="ascii")
    store = root/"store"
    store.mkdir(mode=0o700)
    with ExitStack() as stack:
        service = recovery.Service(root, args.execs, keys, pins)
        service.settings.update(address=args.address, port=args.port, members=[
            dict(member=k, certificateSha256=sha256(ssl.PEM_cert_to_DER_cert(v)).hexdigest())
            for k, v in certs.items()])
        stack.callback(recovery.drain, store)
        stack.callback(service.stop)
        initial = dict(service.start(store), address=args.address)
        service.settings["port"] = initial["port"]
        send("ready", endpoint=initial, certificates=certs, authority=(keys/"ca.pem").read_text("ascii"),
             issued=time.time())
        runs = receive("paused")["runs"]
        require(set(runs) == set(MEMBERS) and all(re.fullmatch(r"[1-9][0-9]{0,19}", v)
                                                   for v in runs.values()), "Wrong runs")

        def markers():
            result = {}
            for owner, run in runs.items():
                folder = store/"owners"/owner/"runs"/run
                pid = (folder/"worker.lock").read_bytes().splitlines()[0]
                require(pid.isdigit() and int(pid)>0 and (folder/"started").read_bytes()==pid+b"\n",
                        "Worker lock mismatch")
                result[owner] = {k:sha(folder/k) for k in ("worker.lock", "started", "submission.json",
                                                          "request.json", "inputs.json")}
            require(result["151"]["started"] != result["152"]["started"], "Same worker")
            return result

        before = markers()
        service.stop()
        require(before == markers(), "Stopping Compute disturbed the workers")
        send("offline")
        receive("disconnected")
        require(dict(service.start(store), address=args.address) == initial and markers() == before,
                "Endpoint or worker changed on restart")
        send("resumed")
        rows = receive("completed")["rows"]
        require(set(rows) == set(MEMBERS), "Missing result")
        files = {}
        for owner, row in rows.items():
            require(row["owner"] == owner and row["id"] == runs[owner] and row["ns"] == MEMBERS[owner]
                    and row["state"] == "completed" and row["ticks"] == 3200, "Incorrect work")
            files[owner] = shared.files(store, row)
            folder = shared.run_dir(store, row)
            require(sha(folder/"output/trace.bin") == shared.TRACES[row["ns"]] and
                    sha(folder/"receipt.json") == row["receiptSha256"], "Wrong receipt or trace")
            for key in ("request.json", "inputs.json", "submission.json"):
                require(files[owner][key] == before[owner][key], "Changed input")
        for record in ("request.json", "receipt.json"):
            require(len(list(store.glob("owners/*/runs/*/"+record))) == 2, "Unexpected run count")
        return dict(markers=before, files=files, rows=rows)


def participant(args, root):
    member = args.shared_role
    peer = "152" if member == "151" else "151"
    keys, endpoint = connect_client(args, root)
    with ExitStack() as stack:
        actor = shared.Researcher(root, args.execs, endpoint, keys, member, "member", stack)
        require(not actor.rows(), "Expected an empty project")
        send("joined")
        receive("begin")
        request = actor.start(MEMBERS[member], True, transfer="nested")
        key = actor.send(request)["id"]
        paused = actor.wait(key, "paused")
        require(paused["owner"] == member and paused["ticks"] == 0, "Initial pause failed")
        send("paused", id=key)
        # A stopped host can drop packets instead of refusing a connection.
        offline = receive("offline").get("expected", "server_unavailable")
        require(offline in ("server_unavailable", "server_timeout"), "Invalid offline expectation")
        actor.send(actor.lookup(request), offline)
        send("disconnected")
        receive("resumed")
        require(actor.send(actor.lookup(request))["id"] == actor.send(request)["id"] == key,
                "Lost or duplicated command")
        rows = actor.rows()
        by_owner = {r["owner"]:r for r in rows}
        require(len(rows) == 2 and by_owner[member] == paused and by_owner[peer]["state"] == "paused"
                and by_owner[peer]["ticks"] == 0, "Unexpected restored queue")
        send("confirmed")
        receive("continue")
        require(actor.send(actor.control("Resume", paused))["id"] == key, "Resume acknowledgement")
        completed = actor.wait(key, "completed")
        if member == "152":
            require(actor.wait(by_owner[peer]["id"], "paused") == by_owner[peer], "Other queue advanced")
        send("finished", row=completed)
        expected = receive("compare")["rows"]
        rows = actor.rows()
        require(len(rows) == 2 and {r["owner"]:r for r in rows} == expected, "Different project histories")
        traces = {k:actor.result(v) for k,v in expected.items()}
        delta = shared.compare(traces["151"], traces["152"])
        copy = actor.snapshot(expected[peer])
        pin = shared.snapshot_digest(copy)
        require(pin == shared.NESTED_SNAPSHOTS[MEMBERS[peer]], "Unexpected colleague model")
        repeat = shared.check_copy(actor.s, copy, traces[peer])
        require(not actor.s.api()["runs"], "Unexpected local queue")
        send("compared")
        receive("release")
        return dict(owner=member, offline=offline, initial=paused, restored=by_owner, rows=expected,
                    peerSnapshot=pin, repeat=repeat, difference=delta)


def coordinate(server, first, second, *, expected_offline="server_unavailable"):
    """Relay only control frames. Both portals communicate directly with Compute."""
    clients = {"151":first, "152":second}
    workers = dict(clients, server=server)

    def write(proc, step, **data):
        proc.stdin.write(json.dumps(dict(step=step, **data)).encode()+b"\n")
        proc.stdin.flush()

    def barrier(step, **data):
        for proc in clients.values():
            write(proc, step, **data)

    def collect(step):
        return {k:read_frame(p, step) for k,p in clients.items()}

    try:
        info = {k:read_frame(p, "installed")["info"] for k,p in workers.items()}
        require(all(v["version"] == info["server"]["version"] and v["project"] == info["server"]["project"]
                    for v in info.values()), "Different projects or versions")
        write(server, "requests", clients={k:v["csr"] for k,v in collect("request").items()})
        ready = read_frame(server, "ready")
        certs = ready.pop("certificates")
        ready.pop("step")
        for key, proc in clients.items():
            write(proc, "ready", certificate=certs[key], **ready)
        collect("joined")
        barrier("begin")
        write(server, "paused", runs={k:v["id"] for k,v in collect("paused").items()})
        read_frame(server, "offline")
        barrier("offline", expected=expected_offline)
        collect("disconnected")
        write(server, "disconnected")
        read_frame(server, "resumed")
        barrier("resumed")
        collect("confirmed")
        rows = {}
        for key in ("152", "151"):
            write(clients[key], "continue")
            rows[key] = read_frame(clients[key], "finished")["row"]
        barrier("compare", rows=rows)
        collect("compared")
        write(server, "completed", rows=rows)
        barrier("release")
        done = {k:read_frame(p, "done") for k,p in workers.items()}
        require(all(v["released"] and workers[k].wait(timeout=45) == 0 for k,v in done.items()), "Worker cleanup")
        return dict(info=info, reports={k:v["report"] for k,v in done.items()})
    finally:
        for proc in workers.values():
            if not proc.stdin.closed:
                proc.stdin.close()
