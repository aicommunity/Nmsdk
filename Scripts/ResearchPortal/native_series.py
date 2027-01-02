"""Independent check of the course's six-point native Fig5 series and repeat."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import tempfile
import time
from xml.etree import ElementTree

from desktop_integration import fig5
from designer_integration import valid_uuid
from dispatch_integration import read, require, sha
from lab_reopen import laboratory
from lab_session import checkpoint


def inside(root, relative):
    dest = (root / relative).resolve(strict=True)
    require(root in dest.parents, "Outside the private experiment")
    return dest


def measurements(folder, delay):
    metadata = read(folder / "trace.json")
    doc = read(folder / "experiment.json")
    columns = metadata["columns"]
    raw = (folder / "trace.bin").read_bytes()
    require(len(raw) == 1280 * len(columns) * 8 and doc["hz"] == metadata["hz"] == 8000 and
            doc["duration"] == 160 and doc["state"] == "Complete" and valid_uuid(doc["runId"]) and
            len(columns) == len(set(columns)) and columns[:2] == ["t0", "t1"], "Incomplete point")
    config = ElementTree.parse(folder / "model" / "Parameters_00.xml")
    for key, expected in (("PGenerator.Delay", delay), ("PGenerator.Amplitude", 1.),
                          ("CSNM.Gain", .3), ("IaF.Gain", 1.)):
        actual = config.findtext(".//Components/" + key.replace(".", "/Parameters/"))
        require(float(actual) == expected, "Wrong model parameter " + key)
    inp, signal = (columns.index(name) for name in ("PGenerator.Output", "CSNM.Output[0]"))
    outputs = []
    first = round(8000 * delay)
    fmt = struct.Struct(f"<{len(columns)}d")
    for i, row in enumerate(fmt.iter_unpack(raw)):
        require(abs(row[0] - i/8000) <= 1e-12 and abs(row[1] - (i+1)/8000) <= 1e-12 and
                row[inp] == float(first <= i < first + 8) and math.isfinite(row[signal]), f"Bad row {i}")
        outputs.append(row[signal])
    summary = dict(trace=doc["runId"], samples=len(outputs), delay=delay, maximum=max(outputs),
                   signalSha256=hashlib.sha256(struct.pack("<1280d", *outputs)).hexdigest(),
                   traceSha256=sha(folder / "trace.bin"))
    return outputs, summary


def verify(home, states, since):
    plan, stopped, finished, opened, repeated = states
    require(all(row["evidence"] == [] for row in states[:-1]) and len(repeated["evidence"]) == 1,
            "Unexpected evidence from a plan, stop, completion or opening a row")
    tracks = repeated["started"]
    require(len(tracks) == len(set(tracks)) == 8 and all(map(valid_uuid, tracks))
            and stopped["started"] == tracks[:2] and finished["started"] == opened["started"] == tracks[:7]
            and opened["lab"]["run"] is None and repeated["lab"]["run"]["id"] == tracks[-1]
            and repeated["lab"]["run"]["phase"] == "completed", "Unverified console sequence")
    series = inside(home, stopped["series"])
    require(finished["series"] == stopped["series"] == opened["series"] == repeated["series"], "Changed plan folder")
    initial = stopped["plan"]
    ready = finished["plan"]
    require(ready == read(series / "experiment.json")["series"] == opened["plan"] == repeated["plan"] and
            {k: v for k, v in initial.items() if k != "points"} ==
            {k: v for k, v in ready.items() if k != "points"} and valid_uuid(ready["id"]), "Changed plan")
    expected = dict(x="PGenerator.Delay", y="", repeats=2, duration=160, metric=0, kind=0, start=0, end=.16,
                    channel="CSNM.Output[0]")
    require(all(ready[k] == v for k, v in expected.items()), "Wrong plan fields")
    points = ready["points"]
    require([p.get("done", False) for p in initial["points"]] == [True, False, False, False, False, False] and
            initial["points"][0] == points[0] and len(points) == 6 and all(p["done"] for p in points),
            "Wrong interruption boundary or repeated completed point")
    summary, curves, folders = [], [], []
    for i, point in enumerate(points):
        delay = [.015, .060, .090][i//2]
        require(point["x"] == delay and point["repeat"] == (i % 2) + 1 and point["samples"] == 1280 and
                point["id"] == f"{ready['id']}-{i}", "Wrong point, repeat number or index")
        dest = inside(series, point["folder"])
        raw, result = measurements(dest, delay)
        require(point["runId"] == result["trace"] and point["value"] == result["maximum"], "Mismatched peak")
        result["repeat"] = point["repeat"]
        curves.append(raw)
        summary.append(result)
        folders.append(dest)
    repeat = inside(home, repeated["directory"])
    raw, result = measurements(repeat, .06)
    require(len(set(folders)) == 6 and repeat not in folders and series not in repeat.parents
            and inside(home, opened["directory"]) == folders[2] and opened["trace"] == summary[2]["trace"]
            and len({r["trace"] for r in summary + [result]}) == 7 and result["trace"] == repeated["trace"]
            and raw == curves[2], "No independent repeat of row 3")
    row, = repeated["evidence"]
    accepted = tracks[:1] + tracks[2:]  # the interrupted worker is not a completed point
    run_key = json.dumps(["course-evidence/1", "neuron-lab", accepted], separators=(",", ":")).encode()
    require(set(row) == {"topic", "skill", "action", "interface", "runKey", "proofKey", "completedAt"}
            and row["interface"] == "window" and row["skill"] == "desktop" and row["topic"] == "07"
            and row["action"] == "resume-series" and row["runKey"] == hashlib.sha256(run_key).hexdigest()
            and re.fullmatch("[0-9a-f]{64}", row["proofKey"]) and int(row["proofKey"], 16)
            and type(row["completedAt"]) is int and since <= row["completedAt"] <= time.time_ns() // 10**6 + 100,
            "Invalid proof or credit for another worker")
    return dict(accepted=[row], observations=dict(consoles=8, afterStop=1, resumedAt=2, completed=6, repeated=3),
                points=summary, repeat=result)


def exercise(args, out):
    inputs = fig5(args.project)
    start = time.time_ns() // 10**6
    with laboratory(args, inputs, "course-series") as (proc, steps):
        try:
            names = ("01-plan", "02-stop", "03-series", "04-open", "05-repeat")
            states = [checkpoint(steps, proc, name, "01-measure" if i == 0 else None)
                      for i, name in enumerate(names)]
            report = verify(steps.parent.resolve(), states, start)
            report["fixtureSha256"] = dict(driver=sha(args.driver), gui=sha(args.gui), console=sha(args.console))
            (steps / "06-exit").touch(exist_ok=False)
            require(proc.wait(timeout=20) == 0, "Probe exit")
        finally:
            for image in steps.glob("*.png"):
                shutil.copyfile(image, out / image.name)
            log = steps.parent / "tests.log"
            if log.is_file():
                shutil.copyfile(log, out / "tests.log")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("driver", "gui", "console", "project", "out"):
        parser.add_argument("--" + key, type=Path, required=key != "out")
    args = parser.parse_args()
    for key in ("driver", "gui", "console", "project"):
        setattr(args, key, getattr(args, key).resolve(strict=True))
    require(b"course-series" in args.driver.read_bytes(), "Rebuild the Qt driver with SeriesPracticeChecks.h")
    with tempfile.TemporaryDirectory(prefix="nm-course-") as tmp:
        out = Path(tmp) if args.out is None else args.out.resolve()
        if args.out:
            require(args.project != out and args.project not in out.parents, "Choose a separate output directory")
            out.mkdir(parents=True, exist_ok=False)
        text = json.dumps(exercise(args, out), indent=2, allow_nan=False)
        (out / "native-series.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
