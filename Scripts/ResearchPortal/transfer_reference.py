"""Station or CTest. Re-measure isolated Fig5 traces without executing a model."""
from pathlib import Path
import argparse
import json

from transfer_check import (CLOCK, COLUMNS, CONTROL, DOC, N, ROOT, ROW, check_materials, check_record,
                            digest, expected, load, need, number, run_id, sha)


def equivalent(rows, reference):
    return len(rows) == len(reference) == N and all(
        a == b if j in (3, 6, 8) else abs(a - b) <= 1e-12
        for row, other in zip(rows, reference) for j, (a, b) in enumerate(zip(row, other))
    )


def measure(rows, plan):
    need(len(rows) == N, "expected 3200 rows")
    observed = {"CSNM": [], "IaF": []}
    first, second = plan["heights"]
    for i, row in enumerate(rows):
        need(len(row) == 9 and all(number(v) for v in row), f"numeric columns {i}")
        need(abs(row[0] - i / CLOCK) <= 1e-12 and abs(row[1] - (i + 1) / CLOCK) <= 1e-12, f"clock {i}")
        need(row[8] == (first if 800 <= i < 808 else second if 2400 <= i < 2408 else 0), f"signal {i}")
        for name, pos in (("CSNM", 3), ("IaF", 6)):
            flag, offset = row[pos:pos + 2]
            if flag == 1:
                need(0 <= offset < 1 / CLOCK, f"event offset {name} {i}")
                observed[name].append(i)
            else:
                need(flag == 0 and offset == -1, f"absent event {name} {i}")
    for name in observed:
        need(observed[name] == plan[name], "event ticks " + name)
    return dict(observed, heights=[rows[800][8], rows[2400][8]])


def verify_bundle(root, archive):
    summary = load(root / "reference.json")
    binaries = summary["binaries"]
    console = next((v for k, v in binaries.items() if k in ("NeuroModelerConsole", "NeuroModelerConsole.exe")), "")
    need(summary["kind"] == "automated-reference" and summary["humanObservation"] is False
         and digest(console) and len(binaries) == 3 and all(digest(v) for v in binaries.values()), "reference provenance")
    engine = None
    ids, instances = set(), set()
    observations = {}
    manifest = {}
    for case, plan in expected().items():
        for repeat in ((False, True) if case != "fixed" else (False,)):
            name = case + ("-repeat" if repeat else "")
            base = root / name
            manifest[name] = {file: sha(base / file) for file in (
                "entry.json", "receipt.json", "manifest.json", "request.json", "result.json", "trace.bin")}
            hashes = manifest[name]
            entry, receipt, meta, request, result = [load(base / (s + ".json")) for s in (
                "entry", "receipt", "manifest", "request", "result")]
            condition = case != "fixed"
            run = receipt["run"]
            ident = run["runId"]
            instance = run["instanceId"]
            need(run_id(ident) and ident not in ids and run_id(instance) and instance not in instances, name + " identity")
            ids.add(ident)
            instances.add(instance)
            need(entry == summary["rows"][name] and entry["state"] == "completed" and entry["ticks"] == entry["targetTicks"] == N
                 and result["ok"] is True and result["id"] == entry["id"] == meta["runId"] == ident, name + " completion")
            need(hashes["receipt.json"] == result["receiptSha256"] == entry["receiptSha256"] and
                 receipt["result"] == {"outcome": "completed", "runId": ident, "artifactSha256": hashes["manifest.json"],
                                       "channels": [{"channelId": "1", "completedTicks": str(N)}]} and
                 meta["requestSha256"] == hashes["request.json"] and meta["traceSha256"] == hashes["trace.bin"],
                 name + " broken chain")
            need(receipt["format"] == request["format"] == "NeuroModeler.Experiment/1" and request["run"] == run and
                 request["initial"] == receipt["initial"] and request["changes"] == [] and request["changeCount"] == "0",
                 name + " request")
            initial = receipt["initial"]
            if engine is None:
                engine = initial
            need(initial == engine and initial["engineSha256"] == console and digest(initial["snapshotSha256"]) and
                 initial["publication"] == "neuron:publication:2022" and
                 initial["experiment"] == entry["experiment"] == result["experiment"] == "neuron:variant:Fig5",
                 name + " initial conditions")
            mode = "interactive" if condition else "fixed"
            need(run["execution"] == "background" and run["mode"] == entry.get("mode", "fixed") == result.get("mode", "fixed") == mode
                 and run["initiatedBy"] == "browser" and
                 request["channels"] == receipt["channels"] == [dict(channelId="1", frequencyHz=CLOCK, targetTicks=str(N),
                                                                  controls=[CONTROL] if condition else [])], name + " addressing")
            need(meta["bytes"] == (base / "trace.bin").stat().st_size == N * ROW.size and meta["encoding"] == "binary64-le"
                 and meta["frequencyHz"] == CLOCK and meta["columns"] == COLUMNS and meta["channelId"] == "1"
                 and meta["instanceId"] == instance and meta["ticks"] == N and meta["timeUnit"] == "s"
                 and meta["potentialUnit"] == "1", name + " metadata")
            if condition:
                need(entry["scheduled"] == entry["confirmed"] == entry["applied"] == 2, name + " command counts")
            changes = receipt["changes"]
            need(len(changes) == len(plan["commands"]) and str(len(changes)) == receipt["changeCount"]
                 and result.get("changes", []) == changes, name + " journal")
            prev = 1
            for n, (change, (tick, level)) in enumerate(zip(changes, plan["commands"]), 1):
                need(change["completedTicks"] == str(tick) and abs(change["modelTimeSeconds"] - tick / CLOCK) <= 1e-12 and
                     change["target"] == CONTROL and change["actor"] == ("replay" if repeat else "browser")
                     and change["runId"] == ident and change["commandId"] == str(n) and change["channelId"] == "1"
                     and change["order"] == "0" and number(change["previous"]) and number(change["accepted"])
                     and change["previous"] == prev and change["accepted"] == level, name + " changed command")
                prev = level
            rows = list(ROW.iter_unpack((base / "trace.bin").read_bytes()))
            data = result["data"]
            need(data["kind"] == "run" and data["version"] == 1 and data["columns"] == COLUMNS and
                 data["hz"] == CLOCK and data["rows"] == N and data["samples"] == list(map(list, rows)) and
                 all(number(v) for row in data["samples"] for v in row), name + " displayed samples")
            values = measure(rows, plan)
            values["matchesArchive"] = equivalent(rows, archive)
            need(values["matchesArchive"] is result["matchesArchive"] is plan["matchesArchive"], name + " archive comparison")
            if repeat:
                original = summary["rows"][case]
                need(run["replayOf"] == original["id"] and
                     all(x["replayOf"] == original["id"] and x["originalReceiptSha256"] == original["receiptSha256"]
                         and x["comparison"] == "match" and x["firstDifference"] == "" for x in (entry, result)) and
                     meta["matches"] is True and meta["firstDifference"] == "" and equivalent(rows, primary),
                     name + " replay comparison")
            else:
                primary = rows
                need(all("replayOf" not in p for p in (entry, run, result)), name + " unexpected replay")
            observations[name] = values
    need(observations.keys() == summary["rows"].keys(), "missing or extra run")
    return {"kind": "automated-reference", "humanObservation": False, "cases": observations,
            "binaries": binaries, "snapshotSha256": engine["snapshotSha256"],
            "files": manifest, "summarySha256": sha(root / "reference.json")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--record", type=Path, default=DOC / "Record.json")
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    archive = check_materials(args.source.resolve())
    report = {"recordCheck": check_record(load(args.record)), "automaticCredit": False}
    if args.bundle:
        report["reference"] = verify_bundle(args.bundle, archive)
    if args.out:
        with args.out.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    print(json.dumps(dict(report["recordCheck"], automaticCredit=False,
                          technicalRuns=len(report.get("reference", {}).get("cases", {})))))


if __name__ == "__main__":
    main()
