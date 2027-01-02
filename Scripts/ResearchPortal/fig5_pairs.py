"""Compare five independent Fig5 experiments, their HTTP replays and a rejected replay."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import zlib

from desktop_integration import DesktopTemp, environment, fig5
from dispatch_integration import Session, command, read, require, sha, stop, until
from queue_replay import frozen, replay
from schedule_delivery import PILOT, TRACE, accepted, counters, interactive, paused, stimulate
from worker_interactive import COLUMNS, FILES, ROW, TARGET, compact, same, sha as digest


# The browser lesson submits out of order. PILOT specifies execution order.
A = ((801, .5), (800, .25), (802, .5), (800, .75))
CASES = {"A": A, "B": A[:2] + A[3:], "C": A[:-1], "D": ((2400, .5),), "E": ((2401, .5),)}
HEIGHTS = {"A": (.75, .5), "B": (.75, .5), "C": (.25, .5), "D": (1., .5), "E": (1., 1.)}
TICKS, HZ = 3200, 8000
EXPERIMENT = "neuron:variant:Fig5"


def expected(key, commands, repeated=False):
    """Derive both orders and the value chain exclusively from submitted commands."""
    plan = [dict(commandId=str(i), runId=key, channelId="1", actor="replay" if repeated else "browser",
                 target=TARGET, tick=str(t), value=a) for i, (t, a) in enumerate(commands, 1)]
    ordered = sorted(plan, key=lambda e: int(e["tick"]))  # stable for the two writes at 800
    changes, previous, last, order = [], 1, None, 0
    for row in ordered:
        event = row.copy()
        tick, level = int(event.pop("tick")), event.pop("value")
        order = order + 1 if tick == last else 0
        changes.append(dict(event, completedTicks=str(tick), order=str(order), modelTimeSeconds=tick / HZ,
                            previous=previous, accepted=level))
        previous, last = level, tick
    # The original schedule retains arrival order. Replay consumes the executed journal.
    return (ordered if repeated else plan), changes


def inspect_samples(name, trace, data, reference):
    same("trace size", TICKS * ROW.size, len(trace))
    samples = data.pop("samples")
    same("HTTP data", dict(version=1, kind="run", columns=COLUMNS, rows=TICKS, hz=HZ), data)
    same("HTTP sample count", TICKS, len(samples))
    pulses, matches = [], True
    rows = list(ROW.iter_unpack(trace))
    for tick, (row, shown, published) in enumerate(zip(rows, samples, reference)):
        require(all(math.isfinite(x) for x in row) and all(type(x) in (float, int) for x in shown)
                and list(row) == shown, f"{name}: invalid HTTP sample at tick {tick}")
        require(all(abs(row[j] - (tick + j) / HZ) <= 1e-12 for j in (0, 1)), f"Clock at tick {tick}")
        if any(abs(x - published[c]) > (0 if c in (3, 6, 8) else 1e-12) for c, x in enumerate(row)):
            matches = False
        if row[8] != 0:
            if not tick or rows[tick - 1][8] == 0:
                pulses.append(dict(tick=tick, height=row[8], length=0))
            same(f"PGenerator.Output at tick {tick}", pulses[-1]["height"], row[8])
            pulses[-1]["length"] += 1
    same(name + " measured pulses", [dict(tick=t, height=a, length=8)
                                    for t, a in zip((800, 2400), HEIGHTS[name])], pulses)
    same(name + " numerical agreement with the publication", name == "E", matches)
    return rows, pulses, matches


def compare(left, right, repeated=False):
    """The first difference in each signal and the first semantic journal difference."""
    first = {}
    for i, name in enumerate(COLUMNS):
        first[name] = next((dict(tick=t, left=x[i], right=y[i])
                            for t, (x, y) in enumerate(zip(left["rows"], right["rows"])) if x[i] != y[i]), None)

    def timeline(run):
        # UUIDs, run IDs and submission ordinals are checked separately in each archive.
        omit = {"runId", "actor" if repeated else "commandId"}
        return {(int(e["completedTicks"]), int(e["order"])): {k: v for k, v in e.items() if k not in omit}
                for e in run["changes"]}

    a, b = timeline(left), timeline(right)
    event = next((dict(tick=t, order=n, left=a.get((t, n)), right=b.get((t, n)))
                  for t, n in sorted(a.keys() | b.keys()) if a.get((t, n)) != b.get((t, n))), None)
    return dict(firstBySignal=first, firstTick=min((d["tick"] for d in first.values() if d), default=None),
                firstEvent=event, identicalBytes=left["trace"] == right["trace"])


def check_file(folder, name, value):
    same(name, value, read(folder / name))
    same(name + " digest", digest(compact(value)), sha(folder / name))


def result(s, out, name, key, initial, reference, original=None):
    repeated = original is not None
    commands = CASES[name]
    row = s.wait(key, "completed")
    same("confirmed commands", (len(commands),) * 3, counters(row))
    same("finished ticks", TICKS, row["ticks"])
    folder = s.run_dir(key)
    request = read(folder / "request.json")
    run = request["run"]
    require(run["runId"] == key and run["mode"] == "interactive" and run["execution"] == "background"
            and run["initiatedBy"] == "browser", f"Wrong run {key}")
    same("initial conditions", initial, request["initial"])
    same("channel", [dict(channelId="1", controls=[TARGET], frequencyHz=HZ, targetTicks=str(TICKS))],
         request["channels"])
    same("empty initial journal", ("0", []), (request["changeCount"], request["changes"]))
    same("queue condition", (EXPERIMENT, TICKS, "browser"),
         (row["experiment"], row["targetTicks"], row.get("initiatedBy", "browser")))
    check_file(folder, "request.json", request)
    same("input digest", initial["snapshotSha256"], sha(folder / "inputs.json"))
    same("snapshot", {n: sha(s.project / n) for n in FILES},
         {p.name: sha(p) for p in (folder / "snapshot").iterdir()})
    plan, changes = expected(key, commands, repeated)
    check_file(folder, "output/schedule.json", plan)
    journal = dict(request, changes=changes, changeCount=str(len(changes)))
    trace = (folder / "output/trace.bin").read_bytes()
    if name in ("A", "B"):
        same("PILOT trace", TRACE, digest(trace))
    receipt = row["receiptSha256"]
    manifest = dict(version=2, runId=key, instanceId=run["instanceId"], channelId="1",
                    requestSha256=sha(folder / "request.json"), traceSha256=digest(trace),
                    scheduleSha256=digest(compact(plan)), journalSha256=digest(compact(journal)),
                    outcome="completed", diagnosticSha256=digest(b""), encoding="binary64-le", columns=COLUMNS,
                    timeUnit="s", potentialUnit="1", frequencyHz=HZ, ticks=TICKS, bytes=len(trace))
    link = {}
    if repeated:
        old = original["row"]
        prior = original["request"]
        require(key != old["id"] and receipt != old["receiptSha256"] and
                run["instanceId"] != prior["run"]["instanceId"], "Replay reused a primary identity")
        same("frozen request", dict(prior, run=dict(prior["run"], runId=key, instanceId=run["instanceId"],
                                                  replayOf=old["id"])), request)
        approval = dict(version=2, runId=key, instanceId=run["instanceId"], replayOf=old["id"],
                        initiatedBy="browser", requestSha256=digest(compact(prior)),
                        receiptSha256=old["receiptSha256"], schedule=expected(old["id"], commands)[0])
        check_file(folder, "approval.json", approval)
        anchor = digest(compact(approval))
        check_file(folder, "binding.json", dict(version=1, runId=key, approvalSha256=anchor, receiptSha256=receipt))
        manifest.update(version=3, approvalSha256=anchor, matches=True, firstDifference="")
        link = dict(replayOf=old["id"], originalReceiptSha256=old["receiptSha256"], comparison="match",
                    firstDifference="")
    else:
        require("replayOf" not in run, "Expected an independent primary")
    check_file(folder, "output/manifest.json", manifest)
    end = dict(runId=key, outcome="completed", artifactSha256=digest(compact(manifest)),
               channels=[dict(channelId="1", completedTicks=str(TICKS))])
    check_file(folder, "receipt.json", dict(journal, result=end))
    same("receipt digest", receipt, sha(folder / "receipt.json"))
    reply = s.api(suffix=f"/{key}/result")
    (out / "http" / (key + ".json")).write_bytes(compact(reply))
    rows, pulses, matches = inspect_samples(name, trace, reply.pop("data"), reference)
    same("result", dict(ok=True, id=key, mode="interactive", experiment=EXPERIMENT, receiptSha256=receipt,
                        changes=changes, matchesArchive=matches, **link), reply)
    same("queue comparison", link, {k: row[k] for k in ("replayOf", "originalReceiptSha256", "comparison",
                                                       "firstDifference") if k in row})
    info = dict(id=key, ticks=TICKS, pulses=pulses, matchesArchive=matches, traceSha256=digest(trace),
                receiptSha256=receipt, journalSha256=manifest["journalSha256"], changes=reply["changes"], **link)
    return dict(row=row, request=request, trace=trace, rows=rows, changes=reply["changes"], info=info)


def run_pair(s, out, name, queue, initial, reference):
    key = accepted(s, interactive())
    paused(s, key, 0)
    sent = [stimulate(key, t, a) for t, a in CASES[name]]
    for i, message in enumerate(sent, 1):
        accepted(s, message, key)
        paused(s, key, i)
    accepted(s, command("resume", id=key), key)
    first = result(s, out, name, key, initial, reference)
    before = frozen(s.run_dir(key))
    index = read(s.home / "queue.json")
    row, = [r for r in index["runs"] if r["id"] == key]
    same("submitted UUIDs", [m["command"] for m in sent], row["events"])
    for i, m in enumerate(sent, 1):
        same("accepted command", dict(id=key, request=m, ordinal=i), index["commands"][m["command"]])
    second = accepted(s, replay(queue, first["row"]))
    repeated = result(s, out, name, second, initial, reference, first)
    comparison = compare(first, repeated, True)
    require(comparison["identicalBytes"] and comparison["firstTick"] is None and comparison["firstEvent"] is None,
            f"{name}: primary and replay differ: {comparison}")
    same("immutable original", before, frozen(s.run_dir(key)))
    ordered = [int(e["commandId"]) for e in first["changes"]]
    if name == "A":
        same("execution ordinals", [2, 4, 1, 3], ordered)
    return first, dict(submitted=sent, executionOrder=ordered, primary=first["info"],
                       replay=repeated["info"], comparison=comparison)


def reject_missing(s, out, first):
    # Use the real stand-alone reader on a private copy. Keep every other ID
    # unchanged so an ordinal mismatch cannot mask the missing write at 802.
    root = s.home.parent / "negative"
    key = first["row"]["id"]
    source = root / key
    shutil.copytree(out / "runs" / key, source)
    before = frozen(source)
    new = "1" if key != "1" else "2"
    instance = "3" if first["request"]["run"]["instanceId"] != "3" else "4"
    schedule = expected(key, A)[0]
    missing = schedule.pop(2)
    same("removed assignment", ("3", "802", .5), (missing["commandId"], missing["tick"], missing["value"]))
    spec = dict(version=1, runId=new, instanceId=instance, replayOf=key, initiatedBy="browser", schedule=schedule,
                requestSha256=sha(source / "request.json"), receiptSha256=sha(source / "receipt.json"))
    path = root / "missing802.json"
    path.write_bytes(compact(spec))
    env = dict(s.env, QT_FORCE_STDERR_LOGGING="1")
    process = subprocess.run([s.console, "--portal-replay", path], cwd=root, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=90, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    diagnostic = "PGenerator.Amplitude at tick 802, commandId=3: approval and archive differ"
    require(process.returncode == 64 and diagnostic.encode() in process.stderr,
            f"Expected refusal at 802, got {process.returncode}: {process.stderr[-500:]!r}")
    same("no new run on refusal", False, (root / new).exists())
    same("unchanged primary on refusal", before, frozen(source))
    check_file(root, path.name, spec)
    shutil.copyfile(path, out / path.name)
    return dict(exitCode=process.returncode, diagnostic=diagnostic, omitted=missing, approvalSha256=sha(path))


def exercise(s, out):
    files = [dict(path=n, bytes=(s.project / n).stat().st_size, sha256=sha(s.project / n)) for n in FILES]
    initial = dict(experiment=EXPERIMENT, publication="neuron:publication:2022", engineSha256=sha(s.console),
                   snapshotSha256=digest(compact(dict(version=1, files=files))))
    archive = zlib.decompress((s.portal.parent / "data/Fig5.dat").read_bytes()[4:])
    same("Fig5 reference", "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e", digest(archive))
    reference = list(ROW.iter_unpack(archive))
    same("PILOT execution order", PILOT, tuple(sorted(A, key=lambda item: item[0])))
    queue = s.api()["queue"]
    records, cases, comparisons = {}, {}, {}
    for name in CASES:
        records[name], cases[name] = run_pair(s, out, name, queue, initial, reference)
    for left, right, tick, event, order in (("A", "B", None, 802, 0), ("A", "C", 800, 800, 1),
                                            ("D", "E", 2400, 2400, 0)):
        label = f"{left}/{right}"
        diff = comparisons[label] = compare(records[left], records[right])
        same(label + " first signal tick", tick, diff["firstTick"])
        same(label + " bytes", tick is None, diff["identicalBytes"])
        pulse = diff["firstBySignal"]["PGenerator.Output"]
        same(label + " generator", tick, pulse and pulse["tick"])
        first = diff["firstEvent"]
        require(first and (first["tick"], first["order"]) == (event, order) and first["right"] is None,
                f"{label}: wrong journal difference {first}")
    hidden = comparisons["A/B"]["firstEvent"]["left"]
    require(hidden["previous"] == hidden["accepted"] == .5, "Expected the unchanged assignment at 802")
    keys = [pair[k]["id"] for pair in cases.values() for k in ("primary", "replay")]
    require(len(set(keys)) == 10 and sorted(keys) == sorted(r["id"] for r in s.api()["runs"]), "Unexpected runs")
    stop(s.web)
    stop(s.manager)
    shutil.copyfile(s.home / "queue.json", out / "queue.json")
    for key in keys:
        folder = s.run_dir(key)
        until(lambda: not (folder / "worker.lock").exists())
        for name in (*frozen(folder), "approval.json", "binding.json"):
            if (folder / name).is_file():
                target = out / "runs" / key / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(folder / name, target)
                same("exported " + name, sha(folder / name), sha(target))
    same("installed inputs", s.before, {p.name: sha(p) for p in s.project.iterdir()})
    return dict(version=1, status="passed", queue=queue, initial=initial, cases=cases, comparisons=comparisons,
                missing802=reject_missing(s, out, records["A"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("portal", "dispatcher", "console", "project", "out"):
        parser.add_argument("--" + arg, required=True, type=Path)
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    files = fig5(project)
    out = args.out.resolve()
    require(project not in out.parents, "Choose an output directory outside Fig5")
    out.mkdir(parents=True, exist_ok=False)
    (out / "http").mkdir()
    with DesktopTemp(prefix="nm-pairs-") as tmp:
        base = Path(tmp).resolve()
        for name in ("ipc", "instances"):
            (base / name).mkdir(mode=0o700)
        s = Session(base, args.portal.resolve(strict=True), args.dispatcher.resolve(strict=True),
                    args.console.resolve(strict=True), project)
        s.env = environment(base, base / "instances")
        try:
            s.start_manager()
            s.start_web()
            report = exercise(s, out)
        finally:
            s.close()
    same("project unchanged", files, fig5(project))
    (out / "fig5-pairs.json").write_bytes(compact(report))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
