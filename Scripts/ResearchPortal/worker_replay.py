"""Verify automatic Fig5 replay with the real console and two private original runs."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

from worker_interactive import (COLUMNS, FILES, ROW, compact, difference, events,
                                exercise, inspect_trace, same, sha)


def read(path):
    return json.loads(path.read_bytes())


def inventory(folder):
    return {p.relative_to(folder).as_posix(): (sha(p.read_bytes()), p.stat().st_mtime_ns)
            for p in folder.rglob("*") if p.is_file()}


def approval(source, number, interface="window"):
    request = read(source / "request.json")
    spec = dict(version=1, runId=str(number), replayOf=source.name, instanceId=str(number + 100),
                initiatedBy=interface, requestSha256=sha((source / "request.json").read_bytes()),
                receiptSha256=sha((source / "receipt.json").read_bytes()))
    if request["run"]["mode"] == "interactive":
        # Reconstruct the approved commands from the original client input.
        # The worker's output cannot establish its own completeness.
        spec["schedule"], _ = events(source.name)
    return spec


def alter_signal(source):
    """Negative control on a disposable copy. Keep the entire hash chain consistent."""
    output = source / "output"
    trace = bytearray((output / "trace.bin").read_bytes())
    offset = 123 * ROW.size + COLUMNS.index("CSNM.Output[2]") * 8
    value, = struct.unpack_from("<d", trace, offset)
    struct.pack_into("<d", trace, offset, value - .125 if value < 0 else value + .125)
    (output / "trace.bin").write_bytes(trace)
    manifest = compact(dict(read(output / "manifest.json"), traceSha256=sha(trace)))
    (output / "manifest.json").write_bytes(manifest)
    receipt = read(source / "receipt.json")
    receipt["result"]["artifactSha256"] = sha(manifest)
    (source / "receipt.json").write_bytes(compact(receipt))


def verify(source, target, spec, pristine, stderr, entry):
    request = read(source / "request.json")
    request["run"].update({key: spec[key] for key in ("runId", "instanceId", "replayOf", "initiatedBy")})
    interactive = request["run"]["mode"] == "interactive"
    plan, changes = events(target.name) if interactive else ([], [])
    for event in plan + changes:
        event["actor"] = "replay"
    journal = dict(request, changes=changes, changeCount=str(len(changes)))
    output = target / "output"
    for name, value in (("approval.json", spec), ("request.json", request), ("output/schedule.json", plan)):
        same(name, value, read(target / name))
        same(name + " bytes", sha(compact(value)), sha((target / name).read_bytes()))
    for path in ["inputs.json", *("snapshot/" + name for name in FILES)]:
        same(path, sha((source / path).read_bytes()), sha((target / path).read_bytes()))
    same("snapshot files", sorted(FILES), sorted(p.name for p in (target / "snapshot").iterdir()))
    trace = (output / "trace.bin").read_bytes()
    entry["signalSha256"] = inspect_trace(trace, 3200, interactive)
    same("first difference vs pristine", None, difference(pristine, trace))
    same("all binary64 samples", sha(pristine), sha(trace))
    first = difference((source / "output/trace.bin").read_bytes(), trace)
    diagnostic = ""
    if entry["exitCode"] == 67:
        if not first or (first["tick"], first["column"]) != (123, "CSNM.Output[2]"):
            raise ValueError(f"unexpected numerical difference: {first}")
        diagnostic = read(output / "manifest.json")["firstDifference"]
        match = re.fullmatch(r"CSNM\.Output\[2\] at tick 123: expected ([^,]+), observed (.+)", diagnostic)
        if not match or diagnostic not in stderr:
            raise ValueError(f"wrong console or manifest diagnostic: {diagnostic!r}, {stderr[-500:]!r}")
        same("reported expected sample", first["reference"], float(match[1]))
        same("reported observed sample", first["actual"], float(match[2]))
    else:
        same("first difference vs original", None, first)
    manifest = dict(version=3, runId=target.name, instanceId=spec["instanceId"], channelId="1",
                    requestSha256=sha(compact(request)), approvalSha256=sha(compact(spec)),
                    scheduleSha256=sha(compact(plan)), journalSha256=sha(compact(journal)),
                    diagnosticSha256=sha(b""), outcome="completed", matches=first is None,
                    firstDifference=diagnostic, encoding="binary64-le", columns=COLUMNS, timeUnit="s",
                    potentialUnit="1", frequencyHz=8000, ticks=3200, bytes=len(trace), traceSha256=sha(trace))
    same("manifest", manifest, read(output / "manifest.json"))
    artifact = sha(compact(manifest))
    same("manifest bytes", artifact, sha((output / "manifest.json").read_bytes()))
    result = dict(runId=target.name, outcome="completed", artifactSha256=artifact,
                  channels=[dict(channelId="1", completedTicks="3200")])
    receipt = dict(journal, result=result)
    same("receipt", receipt, read(target / "receipt.json"))
    same("receipt bytes", sha(compact(receipt)), sha((target / "receipt.json").read_bytes()))
    anchor = dict(version=1, runId=target.name, approvalSha256=sha(compact(spec)),
                  receiptSha256=sha(compact(receipt)))
    same("independent terminal binding", compact(anchor), (target / "binding.json").read_bytes())
    entry.update(bindingSha256=sha(compact(anchor)), ticks=3200, changes=changes, matches=first is None, firstDifference=first,
                 diagnostic=diagnostic, traceSha256=sha(trace), artifactSha256=artifact,
                 scheduleSha256=manifest["scheduleSha256"], receiptSha256=sha(compact(receipt)))


def invoke(console, source, spec, expected, pristine, name, entry):
    folder = source.parent
    target = folder / spec["runId"]
    before = inventory(source)
    duplicate = name == "duplicate"
    same("existing replay", duplicate, target.exists())
    previous = inventory(target) if duplicate else None
    approval_file = folder / f"approval-{name}.json"
    approval_file.write_bytes(compact(spec))
    home = folder / f"profile-{name}"
    home.mkdir()
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_FORCE_STDERR_LOGGING="1", NMSDK_LLM_ENABLE="0")
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
        env[key] = str(home)
    process = subprocess.run([console, "--portal-replay", approval_file], cwd=home, env=env,
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=90,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    stderr = process.stderr.decode(errors="replace")
    entry.update(exitCode=process.returncode, runId=target.name, replayOf=source.name,
                 approvalSha256=sha(compact(spec)))
    same("unchanged original", before, inventory(source))
    same("unchanged approval", compact(spec), approval_file.read_bytes())
    if process.returncode != expected:
        raise ValueError(f"expected exit {expected}, got {process.returncode}: {stderr[-900:]}")
    if duplicate:
        same("existing replay unchanged", previous, inventory(target))
    elif expected == 64:
        if name == "missing802":
            message = "PGenerator.Amplitude at tick 802, commandId=93: approval and archive differ"
            if message not in stderr:
                raise ValueError(f"missing first schedule discrepancy: {stderr[-500:]}")
            entry["diagnostic"] = message
        for path in ("started", "receipt.json", "binding.json", "output/trace.bin"):
            same(f"no {path} on refusal", False, (target / path).exists())
    else:
        verify(source, target, spec, pristine, stderr, entry)
    entry["ok"] = True


def exercise_replays(console, project, base, report):
    files = {name: (project / name).read_bytes() for name in FILES}
    fixed, interactive = base / "5", base / "6"
    traces, originals = {}, {}
    cases = report["cases"]
    for source, mode in ((fixed, "fixed"), (interactive, "interactive")):
        entry = cases[mode] = dict(ok=False)
        traces[source.name] = exercise(console, source, files, report["engineSha256"], mode, entry)
        originals[source.name] = inventory(source)
        entry["ok"] = True

    def run(name, source, spec, expected=64):
        entry = cases[name] = dict(ok=False)
        invoke(console, source, spec, expected, traces[source.name], name, entry)

    fixed_spec = approval(fixed, 11)
    interactive_spec = approval(interactive, 12, "browser")
    run("fixedReplay", fixed, fixed_spec, 0)
    run("interactiveReplay", interactive, interactive_spec, 0)
    run("duplicate", interactive, interactive_spec)
    missing = approval(interactive, 13)
    same("removed boundary", "802", missing["schedule"].pop()["tick"])
    run("missing802", interactive, missing)
    run("fixedWithSchedule", fixed, dict(approval(fixed, 14), schedule=[]))
    absent = approval(interactive, 15)
    del absent["schedule"]
    run("noSchedule", interactive, absent)
    run("wrongRequest", fixed, dict(approval(fixed, 16), requestSha256="0" * 64))
    run("wrongReceipt", interactive, dict(approval(interactive, 17), receiptSha256="0" * 64))
    incomplete = base / "missing" / fixed.name
    shutil.copytree(fixed, incomplete)
    (incomplete / "snapshot/Parameters_00.xml").unlink()
    run("missingSnapshot", incomplete, approval(incomplete, 18))
    altered = base / "altered" / interactive.name
    shutil.copytree(interactive, altered)
    alter_signal(altered)
    run("changedSignal", altered, approval(altered, 19), 67)
    for name, original in originals.items():
        same("immutable original " + name, original, inventory(base / name))
    report["originalsUnchanged"] = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--console", required=True, type=Path)
    parser.add_argument("--project", required=True, type=Path)
    args = parser.parse_args()
    console = args.console.resolve(strict=True)
    report = dict(ok=False, engineSha256=sha(console.read_bytes()), cases={}, firstDifference=None)
    try:
        with tempfile.TemporaryDirectory(prefix="nm-replay-") as tmp:
            exercise_replays(console, args.project, Path(tmp).resolve(), report)
        report["ok"] = True
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, IndexError, subprocess.TimeoutExpired) as exc:
        report["firstDifference"] = dict(case=next(reversed(report["cases"]), "setup"), error=str(exc))
    print(compact(report).decode())
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
