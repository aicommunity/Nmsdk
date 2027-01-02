"""Stop a disposable compute service, reconnect a second workstation and check durable commands."""
from contextlib import ExitStack
import json
import shutil
import subprocess

from dispatch_integration import Session, read, require, sha, stop, until, replace_once
import network_inspect as api
import network_shared as shared


def drain(store):
    # The test may have stopped its service deliberately. Only touch the
    # dedicated temporary worker directories after that service has exited.
    for control in store.glob("owners/*/runs/*/control.json"):
        if (control.parent/"receipt.json").exists():
            continue
        data = read(control)
        data.update(action="cancel", command=shared.uid())
        tmp = control.with_suffix(".cleanup")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        until(lambda: replace_once(tmp, control), 8)
    until(lambda: not list(store.glob("owners/*/runs/*/worker.lock")), 25)


class Service:
    def __init__(self, base, args, keys, pins):
        self.home = base/"service"
        self.home.mkdir()
        self.session = Session(self.home, args.portal, args.dispatcher, args.console, args.project)
        self.args = args
        self.config = self.home/"settings.json"
        self.pin = pins["server"]
        self.settings = dict(version=1, address="127.0.0.1", port=0, identity=api.identity(keys, "server"),
                             members=[dict(member=member, certificateSha256=pins[key])
                                      for member, key in [("151", "member"), ("152", "colleague"),
                                                          ("151", "unknown")]])
        self.process = None

    def command(self, store, machine):
        api.export(self.config, dict(self.settings, machine=machine))
        return [self.args.compute, "--workspace", store, "--console", self.args.console,
                "--config", self.config, "--fig5", self.session.project]

    def start(self, store, machine="31"):
        require(self.process is None, "Duplicate service")
        self.process, response = self.session.start(self.command(store, machine))
        ready, number = response.split()
        require(ready == "READY" and 0 < int(number) < 65536, response)
        return dict(address="127.0.0.1", port=int(number), machine=machine,
                    engineSha256=sha(self.args.console), certificateSha256=self.pin)

    def rejected(self, store, machine, text):
        result = subprocess.run(self.command(store, machine), cwd=self.home, env=self.session.env, capture_output=True,
                                stdin=subprocess.DEVNULL, timeout=25)
        require(result.returncode == 2 and text in result.stderr, result.stderr[-250:])

    def stop(self):
        stop(self.process)
        self.process = None


def restore(args, base):
    keys = base/"credentials"
    keys.mkdir()
    pins = api.provision(args.openssl, keys)
    store, replacement = base/"primary", base/"replacement"
    for folder in (store, replacement):
        folder.mkdir()
    with ExitStack() as stack:
        service = Service(base, args, keys, pins)
        stack.callback(drain, store)
        stack.callback(drain, replacement)
        stack.callback(service.stop)

        def researcher(name, endpoint, member="151", certificate="member"):
            directory = base/name
            directory.mkdir()
            return shared.Researcher(directory, args, endpoint, keys, member, certificate, stack)

        first = researcher("desktop", service.start(store))
        profile = api.inspect(first.s, "win")
        start = first.start(2, True)
        key = first.send(start)["id"]
        paused = first.wait(key, "paused")
        path = shared.run_dir(store, paused)
        lock = path/"worker.lock"
        request = sha(path/"request.json")
        identity = lock.read_bytes()
        pid = int(identity.splitlines()[0])
        require(pid > 0 and paused["ticks"] == 0, "Missing paused worker")
        service.rejected(store, "31", b"busy")
        service.stop()
        unavailable = api.inspect(first.s, "win", 409)["error"]
        require(unavailable == "server_unavailable", unavailable)
        first.send(first.lookup(start), "server_unavailable")
        require(lock.read_bytes() == identity, "Worker stopped during disconnection")
        stop(first.s.web)
        stop(first.s.manager)
        service.rejected(store, "32", b"workspace identity")
        require(lock.read_bytes() == identity, "Wrong machine touched a paused worker")
        # Same name, same machine number, same TLS certificate, engine and
        # project, but a different data directory. Never retry into that store.
        other = researcher("other-store", service.start(replacement))
        alt = api.inspect(other.s, "win")
        require({k: v for k, v in alt.items() if k not in ("workspaceId", "binding")} ==
                {k: v for k, v in profile.items() if k not in ("workspaceId", "binding")} and
                alt["workspaceId"] != profile["workspaceId"] and alt["binding"] != profile["binding"],
                "Store identities collapsed")
        other.send(start, "server_changed")
        other.send(first.lookup(start), "server_changed")
        require(not other.rows() and not (replacement/"owners").exists(), "Start repeated in wrong store")
        service.stop()
        service.rejected(replacement, "32", b"workspace identity")

        # A separate, pre-authorized client key on a fresh desktop resolves
        # to the same member. Local browser storage is not copied.
        live = service.start(store)
        moved = researcher("notebook", live, certificate="unknown")
        colleague = researcher("colleague", live, "152", "colleague")
        recovered = api.inspect(moved.s, "win")
        require(recovered == profile and moved.s.home != first.s.home, "Changed profile")
        require(moved.send(moved.lookup(start))["id"] == key == moved.send(start)["id"], "Lost command")
        require(len(moved.rows()) == 1 and moved.wait(key, "paused") == paused and
                sha(path/"request.json") == request and lock.read_bytes() == identity, "Changed worker")
        colleague.send(colleague.lookup(start), "unknown_command")
        colleague.send(colleague.control("Resume", paused), "access_denied")
        resume = moved.control("Resume", paused)
        require(moved.send(resume)["id"] == key, "Resume acknowledgement")
        completed = moved.wait(key, "completed")
        left = moved.result(completed)
        files = shared.files(store, completed)
        require(colleague.result(completed) == left and sha(path/"output/trace.bin") == shared.TRACES[2],
                "Changed output")
        control = colleague.start(3, True)
        cancel_key = colleague.send(control)["id"]
        another = colleague.wait(cancel_key, "paused")
        cancel = colleague.control("Cancel", another)
        require(colleague.send(cancel)["id"] == cancel_key, "Cancel acknowledgement")
        cancelled = colleague.wait(cancel_key, "cancelled")
        require(cancelled["ticks"] == 0 and cancelled["receiptSha256"] == "", "Cancellation mistaken for completion")
        service.stop()

        # Integrity failures use private copies, never the original files.
        damaged = base/"invalid"
        shutil.copytree(store, damaged)
        journal = damaged/"owners/151/queue.json"
        index = read(journal)
        require(start["command"] in index["commands"] and resume["command"] in index["commands"], "Lost audit log")
        index["commands"].pop(start["command"])
        journal.write_text(json.dumps(index, sort_keys=True, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        service.rejected(damaged, "31", b"Compute queue index changed")
        shutil.copyfile(store/"owners/151/queue.json", journal)
        record = shared.run_dir(damaged, completed)/"submission.json"
        record.write_bytes(record.read_bytes()+b"\n")
        service.rejected(damaged, "31", b"Inconsistent shared Fig5 submission")
        shutil.copyfile(path/"submission.json", record)
        # A damaged identity must fail before entering even the first queue.
        # Both submitted items have finished, so use a separate disposable
        # directory to test legacy startup without sharing live work.
        marker = damaged/"project-identity.json"
        marker.write_bytes(b"{}")
        journal.write_bytes(b"{}")
        service.rejected(damaged, "31", b"workspace identity")
        require(journal.read_bytes() == b"{}", "Invalid store changed a queue")
        marker.unlink()
        service.rejected(damaged, "31", b"Cannot read queue index")
        require(not marker.exists(), "Invalid legacy store received an identity")
        shutil.copyfile(store/"owners/151/queue.json", journal)
        service.start(damaged)
        require(read(marker)["workspaceId"] != profile["workspaceId"], "Copied store kept a stale binding")
        service.stop()

        back = service.start(store)
        again = researcher("desktop-again", back)
        peer = researcher("colleague-again", back, "152", "colleague")
        for user, cmd, target in [(again, start, key), (again, resume, key), (peer, cancel, cancel_key)]:
            require(user.send(user.lookup(cmd))["id"] == target == user.send(cmd)["id"], "Lost durable response")
        rows = again.rows()
        require(len(rows) == 2 and completed in rows and cancelled in rows and rows == peer.rows(), "Final state lost")
        require(again.result(completed) == left and shared.files(store, completed) == files, "Receipt changed")
        require(all(not s.s.api()["runs"] for s in (moved, colleague, again, peer, other)), "Local job created")
        require(service.session.before == {p.name: sha(p) for p in service.session.project.iterdir()}, "Model changed")
        return dict(status="passed", runs=rows, profiles=[profile, alt, recovered], workerPid=pid,
                    start=start, resume=resume, cancel=cancel, trace=shared.TRACES[2], files=files,
                    unavailability=unavailable, preservedWorker=True, separateClientKeys=pins["member"] != pins["unknown"],
                    rejected=["duplicateService", "newMachine", "newWorkspace", "wrongStoreMachine",
                              "foreignLookup", "foreignResume", "missingCommand", "changedSubmission", "damagedIdentity"])


def trial(args, base, browser):
    if browser:
        from browser_recovery import exercise
        return shared.trial(args, base, browser, exercise, independent=True)
    return restore(args, base)


if __name__ == "__main__":
    shared.execute(trial)
