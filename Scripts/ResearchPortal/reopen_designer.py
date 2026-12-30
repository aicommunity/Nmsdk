"""Verify HTTP addressing across identical Fig5 projects reopened in the same Qt window."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path

from application_run import current, start
from background_designer import request
from designer_integration import Designer, edit, valid_uuid, verify_state
from desktop_integration import DesktopTemp, environment, fig5, launch
from dispatch_integration import Session, require, sha
from live_designer import step
from save_designer import operation, snapshot


def pending(state):
    # Each is an unsent command from a real observation. Reusing an accepted
    # command would exercise the receipt cache instead of the address check.
    return (edit(state, 0.25), operation(state, "save"), operation(state, "copy"),
            start(state), request(state))


def exercise(api, base, first, second, files):
    home = base / "desktop-01"
    steps = home / "steps"
    driver = api.known[first][0]
    projects = (home / "Fig5", home / "peer/Fig5", base / "desktop-02/Fig5", api.session.project)
    outputs = (base / "copies", home / "ApplicationRuns", base / "desktop-02/ApplicationRuns",
               api.session.home / "runs")
    projects[1].mkdir(parents=True)
    for name, data in files.items():
        (projects[1] / name).write_bytes(data)
    original, neighbour = api.inspect(first), api.inspect(second)
    require(original["pid"] != neighbour["pid"] and all(fig5(p) == files for p in projects),
            "Expected independent processes and identical Fig5 inputs")
    initial = snapshot(*projects)
    sent = set()
    refusals = Counter()
    refused = []

    def unchanged():
        require(api.inspect(second) == neighbour, "Another Designer changed")
        require(api.session.api()["runs"] == [] and current(api, original) is None
                and current(api, neighbour) is None, "A calculation was accepted")
        require(all(folder.is_dir() and not any(folder.iterdir()) for folder in outputs),
                "Unexpected copy or calculation files")
        require(snapshot(*projects) == initial, "A project file changed, appeared or disappeared")

    def reject(stage, messages, reason):
        for message in messages:
            require(message["command"] not in sent, "Replayed test command")
            sent.add(message["command"])
            if message["action"] == "submit":
                response = api.session.api(message, status=409)
                require(response == dict(ok=False, error=reason), "Unexpected queue refusal")
            else:
                response = api.post(message)
                require(response == dict(ok=False, error=reason, version=1, id=first, pid=original["pid"]),
                        f"Unexpected response for {stage}: {response}")
            refused.append(dict(stage=stage, request=message, response=response))
            refusals[reason] += 1
        unchanged()

    seen = set()

    def opening(state):
        verify_state(state, 1, False)
        ids = {state["project"], state["revision"], state["channels"][0]["channel"]}
        require(len(ids) == 3 and not seen.intersection(ids), "An opening reused an address")
        seen.update(ids)

    opening(neighbour)
    opening(original)
    unchanged()
    (steps / "reopen.flag").touch(exist_ok=False)
    a_to_b, a_to_a = pending(original), pending(original)
    step(steps, driver, "01-input", "01-peer")
    peer = api.inspect(first)
    opening(peer)
    reject("peer", a_to_b, "project_changed")
    require(api.inspect(first) == peer, "Stale A changed B")
    b_to_a = pending(peer)
    step(steps, driver, "02-return", "02-home")
    returned = api.inspect(first)
    opening(returned)
    reject("returned", a_to_a + b_to_a, "project_changed")
    require(api.inspect(first) == returned, "An old address changed reopened A")

    # No inspect between the two native opens, or before the first stale write.
    blind = pending(returned)
    step(steps, driver, "03-roundtrip", "03-home")
    reject("unobserved", blind, "project_changed")
    fresh = api.inspect(first)
    opening(fresh)

    def inserted(state, index):
        result = api.inspect(first)
        blank = result["channels"][index]
        rows = [dict(state["channels"][0], index=1 - index)]
        rows.insert(index, blank)
        keys = {blank["channel"], result["revision"]}
        require(len(keys) == 2 and all(valid_uuid(key) for key in keys) and not seen.intersection(keys)
                and blank == dict(index=index, amplitude=None, channel=blank["channel"])
                and result == dict(state, revision=result["revision"], dirty=True, channels=rows),
                "Channel insertion lost the addressed engine")
        seen.update(keys)
        return result

    before_return = pending(fresh)
    step(steps, driver, "04-insert", "04-added")
    added = inserted(fresh, 1)
    removed = dict(edit(added, 0.75), channel=added["channels"][1]["channel"])
    step(steps, driver, "05-remove", "05-restored")
    restored = api.inspect(first)
    require(valid_uuid(restored["revision"]) and restored["revision"] not in seen
            and restored == dict(fresh, revision=restored["revision"]), "Wrong restored channel or revision")
    seen.add(restored["revision"])
    reject("removed", (removed,), "channel_changed")
    reject("restored", before_return, "revision_conflict")
    require(api.inspect(first) == restored, "Stale command wrote after channel removal")
    fresh_edit = edit(restored, 0.5)
    accepted = api.post(fresh_edit)
    final = api.accepted(restored, fresh_edit, accepted)
    seen.add(final["revision"])
    before_move = pending(final)
    step(steps, driver, "06-shift", "06-shifted")
    shifted = inserted(final, 0)
    reject("shifted", before_move, "revision_conflict")
    require(api.inspect(first) == shifted, "Stale command wrote after channel insertion")
    blank, moved = shifted["channels"]
    sent_edit = dict(edit(shifted, 0.375), channel=moved["channel"])
    reply = api.post(sent_edit)
    result = api.inspect(first)
    require(valid_uuid(result["revision"]) and result["revision"] not in seen
            and result == dict(shifted, revision=result["revision"], channels=[blank, dict(moved, amplitude=0.375)])
            and reply == dict(result, command=sent_edit["command"], replayed=False, applied=0.375),
            "Fresh edit did not follow the original channel to index one")
    step(steps, driver, "07-check", "07-verified")
    require(api.inspect(first) == result and (steps / "live.txt").read_text(encoding="utf-8").splitlines()[-1] == "OK PASS",
            "Fresh edit not confirmed by the native model")
    unchanged()
    require(refusals == dict(project_changed=20, revision_conflict=10, channel_changed=1),
            "Incomplete address checks")
    return dict(refusals=refusals, refused=refused,
                states=dict(original=original, neighbour=neighbour, peer=peer, returned=returned, fresh=fresh,
                            added=added, restored=restored, edited=final, shifted=shifted, result=result),
                accepted=[dict(request=fresh_edit, response=accepted), dict(request=sent_edit, response=reply)],
                native=(steps / "live.txt").read_text(encoding="utf-8").splitlines())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "gui", "driver", "project"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    files = fig5(project)
    with DesktopTemp(prefix="nm-reopen-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances, copies = base / "instances", base / "copies"
        for path in (instances, copies, base / "ipc"):
            path.mkdir(mode=0o700)
        session = Session(base, args.portal.resolve(strict=True), args.dispatcher.resolve(strict=True),
                          args.console.resolve(strict=True), project)
        session.env = environment(base, instances)
        stack.callback(session.close)
        known = {}
        first = launch(stack, args.driver.resolve(strict=True), instances, files, known, live=True,
                       copies=copies, application_runs=base / "desktop-01/ApplicationRuns")
        second = launch(stack, args.gui.resolve(strict=True), instances, files, known, copies=copies,
                        application_runs=base / "desktop-02/ApplicationRuns")
        session.start_manager()
        session.start_web()
        api = Designer(session, known)
        api.online()
        evidence = exercise(api, base, first, second, files)
    require(fig5(project) == files, "Original inputs changed")
    print(json.dumps(dict(status="passed", gui_sha256=sha(args.gui), driver_sha256=sha(args.driver),
                          portal_sha256=sha(args.portal), dispatcher_sha256=sha(args.dispatcher),
                          **evidence), indent=2))


if __name__ == "__main__":
    main()
