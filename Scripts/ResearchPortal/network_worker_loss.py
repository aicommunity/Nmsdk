"""Linux integration trial. Interrupt only the paused console started in this disposable workspace."""
from contextlib import ExitStack
from pathlib import Path
import os
import select
import signal
import sys

from dispatch_integration import require, sha
import network_inspect as api
import network_recovery as recovery
import network_shared as shared


def interrupt_worker(directory, console):
    # Hold a kernel reference while checking identity. Never signal a bare PID.
    pid = int((directory/"worker.lock").read_bytes().splitlines()[0])
    require(pid > 1, "Missing worker")
    handle = os.pidfd_open(pid)
    try:
        proc = Path("/proc")/str(pid)
        require((proc/"exe").samefile(console) and (proc/"cwd").samefile(directory) and
                (proc/"cmdline").read_bytes().split(b"\0")[1:] == [b"--portal-run", os.fsencode(directory), b""],
                "Not this trial's console")
        signal.pidfd_send_signal(handle, signal.SIGKILL)
        poller = select.poll()
        poller.register(handle, select.POLLIN)
        require(any(events & select.POLLIN for _, events in poller.poll(5000)), "Worker still running")
    finally:
        os.close(handle)


def missing_receipt(args, base, browser):
    """Test a terminal row with 3200 ticks but no verified result, using only a copy."""
    import shutil
    from playwright.sync_api import expect, sync_playwright
    from browser_shared import Participant

    keys, store, copy = base/"credentials", base/"original", base/"copy"
    keys.mkdir()
    store.mkdir()
    pins = api.provision(args.openssl, keys)
    with ExitStack() as stack:
        service = recovery.Service(base, args, keys, pins)
        stack.callback(recovery.drain, store)
        stack.callback(service.stop)
        initial = shared.Researcher(base, args, service.start(store), keys, "151", "member", stack)
        key = initial.send(initial.start(2, False))["id"]
        completed = initial.wait(key, "completed")
        initial.result(completed)
        service.stop()
        shutil.copytree(store, copy, ignore=shutil.ignore_patterns("receipt.json"))
        pair = service.start(copy)
        rows = []
        with sync_playwright() as pw:
            app = getattr(pw, browser).launch()
            try:
                for member, cert, width in (("151", "member", 320), ("152", "colleague", 1360)):
                    folder = base/member
                    folder.mkdir()
                    client = shared.Researcher(folder, args, pair, keys, member, cert, stack)
                    failed = client.wait(key, "failed")
                    require(failed["ticks"] == 3200 and not failed["receiptSha256"], "Unexpected failed run")
                    page = app.new_page(viewport=dict(width=width, height=900))
                    person = Participant(page, client.s.url, base)
                    require(person.open() == [failed], "Wrong history")
                    row = person.row(failed)
                    expect(row).to_contain_text("Результат не подтверждён")
                    expect(row).to_contain_text("Продолжить этот расчёт нельзя")
                    expect(row.locator("button:visible")).to_have_count(0)
                    require(("Подготовить расчёт" in row.inner_text()) == (member == "151"), "Wrong owner hint")
                    require(row.evaluate("e => e.scrollWidth <= e.clientWidth + 1"), "Overflow in failed row")
                    require(not person.errors and [p["action"] for p in person.posts] == ["inspectServer", "projectRuns"],
                            "Unexpected requests or browser errors")
                    rows.append(dict(member=member, width=width, text=row.inner_text()))
                    person.close()
                    page.close()
            finally:
                app.close()
        require(sha(shared.run_dir(store, completed)/"receipt.json") == completed["receiptSha256"],
                "Original receipt changed")
        return dict(status="passed", runs=[failed], views=rows)


def trial(args, base, browser):
    if browser:
        return missing_receipt(args, base, browser)
    require(sys.platform == "linux" and hasattr(os, "pidfd_open") and
            hasattr(signal, "pidfd_send_signal"), "Linux with pidfd support required")
    keys, store = base/"credentials", base/"store"
    keys.mkdir()
    store.mkdir()
    pins = api.provision(args.openssl, keys)
    with ExitStack() as stack:
        service = recovery.Service(base, args, keys, pins)
        stack.callback(recovery.drain, store)
        stack.callback(service.stop)

        def connect(name):
            folder = base/name
            folder.mkdir()
            return shared.Researcher(folder, args, service.start(store), keys, "151", "member", stack)

        first = connect("initial")
        start = first.start(2, True, transfer="nested")
        key = first.send(start)["id"]
        paused = first.wait(key, "paused")
        path = shared.run_dir(store, paused)
        request = sha(path/"request.json")
        require(paused["ticks"] == 0 and not (path/"receipt.json").exists(), "Not paused before tick one")
        service.stop()
        first.send(first.lookup(start), "server_unavailable")
        interrupt_worker(path, args.console)

        second = connect("reconnected")
        failed = second.wait(key, "failed")
        require(failed["ticks"] == 0 and not failed["receiptSha256"], "Unconfirmed result advertised")
        require(second.send(second.lookup(start))["id"] == second.send(start)["id"] == key and
                second.rows() == [failed], "Lost or duplicated failed submission")
        second.send(second.control("Resume", failed), "run_already_finished")
        for action in ("Result", "Snapshot"):
            second.send(second.request(action, owner=failed["owner"], id=key, receiptSha256="a"*64),
                        "result_unavailable")
        fresh = second.start(2, False, transfer="nested")
        other = second.send(fresh)["id"]
        require(other != key, "Reused failed worker")
        done = second.wait(other, "completed")
        trace = second.result(done)
        calculation = shared.check_copy(second.s, second.snapshot(done), trace)
        service.stop()
        last = connect("reopened")
        rows = last.rows()
        require(len(rows) == 2 and failed in rows and done in rows and last.result(done) == trace and
                last.send(last.lookup(start))["id"] == key and last.send(last.lookup(fresh))["id"] == other,
                "Lost history after second restart")
        require(sha(path/"request.json") == request and not (path/"receipt.json").exists() and
                not (path/"worker.lock").exists(), "Unexpected receipt or worker")
        require(all(not client.s.api()["runs"] for client in (first, second, last)), "Unexpected local job")
        return dict(status="passed", runs=rows, request=request, calculation=calculation,
                    rejected=["server_unavailable", "run_already_finished", "result_unavailable"],
                    restarts=2, original=key, replacement=other)


if __name__ == "__main__":
    shared.execute(trial)
