"""Compare both Watch tabs with one approved Fig5 measurement from the portal."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from example_plots import require, trace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ResearchPortal"))
from network_shared import check_signals, NESTED_SNAPSHOTS, SNAPSHOTS, TRACES, snapshot_digest, snapshot_layout


def compare(mode, report, rows, measurements=None, *, historical=False):
    columns = [("PGenerator", 8)] if mode == "watch-fig5-input" else [("IaF", 5), ("CSNM", 2)]
    require(report["test"] == mode and len(report["evidence"]) == 4, "expected two openings")
    for number, item in enumerate(report["evidence"]):
        opening, batch = divmod(number, 2)
        count = (batch + 1) * 1600
        require(item["opening"] == opening and abs(item["time"] - count/8000) < 1e-12, "model time")
        graph, = item["graphs"]
        require(len(graph["series"]) == len(columns), "wrong number of curves")
        for (name, col), series in zip(columns, graph["series"]):
            if not historical:
                require(len(series["samples"]) == count, f"{name}: expected one chart point per tick")
            samples = trace(graph, series, (name, "Output", 0), 8000, count, 0)
            for k, value in enumerate(samples):
                require(value == rows[k][col], f"{name}, opening {opening}, tick {k}: {value} vs {rows[k][col]}")
            if measurements is not None:
                packed = struct.pack(f"<{count}d", *samples)
                measurements[f"{name}-{opening}-{count}"] = dict(signal=sha256(packed).hexdigest(),
                                                                points=len(series["samples"]))
    return [name for name, _ in columns]


def read_reference(reference):
    data = reference.read_bytes()
    fingerprint = sha256(data).hexdigest()
    require(fingerprint in TRACES.values() and len(data) == 3200*72, "unknown Fig5 measurement")
    ns = next(n for n, digest in TRACES.items() if digest == fingerprint)
    rows = list(struct.iter_unpack("<9d", data))
    return ns, fingerprint, rows


def compare_saved(reference, first, second):
    """Recheck all samples. The two builds may emit different counts of duplicate points."""
    ns, fingerprint, rows = read_reference(reference)
    require(not first.samefile(second), "expected independent report directories")
    results = []
    for directory in (first, second):
        record = json.loads((directory / "verified.json").read_bytes())
        require(record["segments"] == ns and record["trace"] == fingerprint and record["ticks"] == len(rows)
                and record["files"] in (SNAPSHOTS[ns], NESTED_SNAPSHOTS[ns]), "wrong project or reference")
        measurements = {}
        for mode in ("watch-fig5", "watch-fig5-input"):
            report = json.loads((directory / (mode + ".json")).read_bytes())
            require(compare(mode, report, rows, measurements, historical=True) == record["curves"][mode], "wrong labels")
            for opening in (0, 1):
                name = f"{mode}-{opening}.png"
                image = (directory / name).read_bytes()
                require(image.startswith(b"\x89PNG\r\n\x1a\n") and
                        sha256(image).hexdigest() == record["screenshots"][name], "wrong chart image")
        results.append(dict(driver=record["driver"], files=record["files"], measurements=measurements))
    a, b = results
    require(a["files"] == b["files"], "different project layouts")
    require(a["driver"] != b["driver"], "same test binary")
    require(all(v["signal"] == b["measurements"][k]["signal"] for k, v in a["measurements"].items()),
            "binary signal mismatch")
    return dict(segments=ns, trace=fingerprint, reports=results)


def recorder_off(raw):
    start = b'<Recorder Class="UStatisticDoubleMatrix">'
    flag = b'<Activity Type="bool" PType="257">1</Activity>'
    require(raw.count(start) == raw.count(b'</Recorder>') == 1, "expected one recorder")
    head, tail = raw.split(start)
    body, rest = tail.split(b'</Recorder>')
    require(body.count(flag) == 1, "recorder state")
    return head + start + body.replace(flag, flag.replace(b'>1<', b'>0<')) + b'</Recorder>' + rest


def measure_recorder(run, binary, files, rows, output, result):
    from statistics import median
    trials = []
    result.pop("curves")
    result.pop("screenshots")
    for enabled in (True, False, False, True, True, False):
        with TemporaryDirectory(prefix="nm-record-") as work:
            for name, content in files.items():
                dest = Path(work) / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not enabled and dest.name in ("Model_00.xml", "Parameters_00.xml"):
                    content = recorder_off(content)
                dest.write_bytes(content)
            os.environ["NMSDK_WATCH_EXAMPLE"] = str(Path(work).resolve())
            proc = run(binary, ["watch-fig5-cost"], timeout=90)
            require(proc.returncode == 0, f"measurement failed: {proc.returncode}")
            report = json.loads(proc.stdout.splitlines()[-1])
            require(report["test"] == "watch-fig5-cost", "wrong driver")
            item, = report["evidence"]
            graph = item.pop("graph")
            require(abs(item["time"] - .4) < 1e-12 and len(graph["series"]) == 2, "wrong final state")
            for series, (name, col) in zip(graph["series"], (("IaF", 5), ("CSNM", 2))):
                values = trace(graph, series, (name, "Output", 0), 8000, 3200, 0)
                data = struct.pack("<3200d", *values)
                require(data == struct.pack("<3200d", *(r[col] for r in rows)), "changed " + name)
                item[name] = sha256(data).hexdigest()
            logs = item["logs"]
            expected = {name + ".Output.txt" for name in ("IaF", "CSNM", "PGenerator")} if enabled else set()
            require(set(logs) == expected and all(v["rows"] == 3200 and v["bytes"] > 0 for v in logs.values()),
                    f"unexpected recorder output: {logs}")
            item["logBytes"] = sum(v["bytes"] for v in logs.values())
            require(0 < item["firstProgressUs"] <= item["completedUs"] and
                    item["renderUs"] > 0 and item["peakBytes"] > 0, "missing measurements")
            trials.append(dict(enabled=enabled, **item))
            print(len(trials), enabled, item["completedUs"], item["logBytes"], flush=True)
    metrics = ("firstProgressUs", "completedUs", "renderUs", "peakBytes", "logBytes")
    result.update(platform=sys.platform, trials=trials, medians={
        key: {k: median(t[k] for t in trials if t["enabled"] == state) for k in metrics}
        for key, state in (("on", True), ("off", False))})
    (output / "measurements.json").write_text(json.dumps(result, indent=2), encoding="utf-8")


def verify_pause(report, rows):
    require(report["test"] == "watch-fig5-pause", "wrong pause driver")
    trial, = report["evidence"]
    count = trial["stopped"]
    require(1000 <= trial["requested"] <= count < 2400 and trial["remaining"] + count + 1 == 3200
            and trial["pauseUs"] > 0, "pause boundary")
    curves = {}
    for key, n in (("pausedGraph", count), ("stepGraph", count + 1), ("graph", 3200)):
        graph = trial[key]
        require(len(graph["series"]) == 2, "wrong Watch series count")
        for series, (name, col) in zip(graph["series"], (("IaF", 5), ("CSNM", 2))):
            require(len(series["samples"]) == n, f"{key}: expected one chart point per tick for {name}")
            values = trace(graph, series, (name, "Output", 0), 8000, n, 0)
            raw = struct.pack(f"<{n}d", *values)
            require(raw == struct.pack(f"<{n}d", *(r[col] for r in rows[:n])), f"{key}: changed {name}")
            curves[f"{name}-{n}"] = sha256(raw).hexdigest()
    with TemporaryDirectory(prefix="nm-paused-") as work:
        names = {"CSNM.Output.txt", "IaF.Output.txt", "PGenerator.Output.txt"}
        require(set(trial["logs"]) == names, "paused logs")
        for name in names:
            (Path(work) / name).write_bytes(base64.b64decode(trial["logs"][name], validate=True))
        logs = check_signals(Path(work), b"".join(struct.pack("<9d", *r) for r in rows))
    return dict(requested=trial["requested"], stopped=count, remaining=trial["remaining"],
                pauseUs=trial["pauseUs"], curves=curves, logs=logs, platform=sys.platform)


def check_download(run, binary, archive, reference, output, measure=False, pause=False):
    ns, fingerprint, rows = read_reference(reference)
    with ZipFile(archive) as package:
        names, approved = snapshot_layout(package.namelist())
        require(len(package.infolist()) == len(names) and
                sum(item.file_size for item in package.infolist()) <= 512*1024, "unexpected ZIP contents")
        files = {name: package.read(name) for name in names}
    digest = snapshot_digest(files)
    require(digest == approved[ns], "model does not match trace")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(segments=ns, trace=fingerprint, files=digest, driver=sha256(binary.read_bytes()).hexdigest(),
                  ticks=len(rows), curves={}, screenshots={})
    if os.name == "nt":
        os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ["SystemRoot"]) / "Fonts"))
    if measure:
        return measure_recorder(run, binary, files, rows, output, result)
    with TemporaryDirectory(prefix="nm-watch-") as work:
        for name, content in files.items():
            dest = Path(work) / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        os.environ["NMSDK_WATCH_EXAMPLE"] = str(Path(work).resolve())
        if pause:
            proc = run(binary, ["watch-fig5-pause"], timeout=90)
            require(proc.returncode == 0, f"pause run failed: {proc.returncode}")
            result.pop("screenshots")
            result.update(verify_pause(json.loads(proc.stdout.splitlines()[-1]), rows))
            (output / "pause.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
            print("Pause and continuation passed", result["stopped"], result["remaining"])
            return
        os.environ["NMSDK_WATCH_SHOTS"] = str(output)
        for mode in ("watch-fig5", "watch-fig5-input"):
            process = run(binary, [mode], timeout=150)
            require(process.returncode == 0, f"{mode} exited {process.returncode}")
            report = json.loads(process.stdout.splitlines()[-1])
            (output / (mode + ".json")).write_bytes(process.stdout.splitlines()[-1])
            result["curves"][mode] = compare(mode, report, rows)
            for opening in (0, 1):
                image = output / f"{mode}-{opening}.png"
                result["screenshots"][image.name] = sha256(image.read_bytes()).hexdigest()
    (output / "verified.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Fig5, {ns} segments, both tabs and both openings passed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Recheck saved Watch reports against a common Fig5 trace")
    cli.add_argument("trace_file", type=Path)
    cli.add_argument("first", type=Path)
    cli.add_argument("second", type=Path)
    args = cli.parse_args()
    print(json.dumps(compare_saved(args.trace_file, args.first, args.second), indent=2))
