"""Observe native-only course evidence through real laboratory controls. No HTTP, no browser."""
import argparse
import csv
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

from designer_integration import valid_uuid
from desktop_integration import fig5
from dispatch_integration import read, require, sha
from fig5_signals import COLUMNS, analyse
from lab_reopen import laboratory
from lab_session import checkpoint


ACTIONS = {"01": "first-step", "02": "compare-tempo", "04": "amplitude", "06": "readback"}
CHECKPOINTS = ("01-reference", "02-mixed", "03-paused", "04-step", "05-slow", "06-fast",
               "07-edit", "08-half", "09-table", "10-copy", "11-read")
COUNTS = (0, 0, 0, 1, 1, 2, 2, 3, 3, 3, 4)


def check_rows(rows, runs, since):
    require(len(rows) == len(runs), "Unexpected evidence count")
    for row, topic, inputs in zip(rows, ACTIONS, runs):
        require(set(row) == {"topic", "skill", "action", "interface", "runKey", "proofKey", "completedAt"}
                and row["interface"] == "window" and row["skill"] == "desktop" and row["topic"] == topic
                and row["action"] == ACTIONS[topic], "Foreign action, extra field or browser credit")
        key = json.dumps(["course-evidence/1", "neuron-lab", inputs], separators=(",", ":")).encode()
        require(row["runKey"] == hashlib.sha256(key).hexdigest(), "Evidence for another run")
        require(re.fullmatch("[0-9a-f]{64}", row["proofKey"]) and int(row["proofKey"], 16)
                and isinstance(row["completedAt"], int) and since <= row["completedAt"] <= time.time_ns() // 10**6 + 100,
                "Invalid proof identity or completion time")
    require(len(set(row["proofKey"] for row in rows)) == len(rows), "Reused proof")


def record(home, event, amplitude, ticks):
    folder = (home / event["directory"]).resolve(strict=True)
    require(home in folder.parents, "Untrusted fixture path")
    data = read(folder / "trace.json")
    doc = read(folder / "experiment.json")
    columns = data["columns"]
    raw = (folder / "trace.bin").read_bytes()
    require(len(raw) == ticks * len(columns) * 8 and doc["runId"] == event["trace"] and
            data["hz"] == doc["hz"] == 8000 and doc["duration"] == 400
            and set(COLUMNS) <= set(columns) and len(set(columns)) == len(columns), "Wrong trace or metadata")
    params = ElementTree.parse(folder / "model" / "Parameters_00.xml")
    values = {key: float(params.findtext(".//Components/" + key.replace(".", "/Parameters/")))
              for key in ["CSNM.Gain", "IaF.Gain", "PGenerator.Amplitude"]}
    require(values == {"CSNM.Gain": .3, "IaF.Gain": 1, "PGenerator.Amplitude": amplitude}, "Wrong stimulus or gain")
    rows = list(struct.iter_unpack(f"<{len(columns)}d", raw))
    indices = [columns.index(name) for name in COLUMNS]
    if ticks == 1:
        require(rows[0][:2] == (0., .000125) and rows[0][indices[-1]] == 0., "Missing first sample")
    else:
        selected = b"".join(struct.pack("<9d", *(row[j] for j in indices)) for row in rows)
        analyse(selected, (amplitude, amplitude))
    return folder, columns, rows, dict(columns=len(columns), samples=len(rows), values=values,
                                       traceSha256=sha(folder / "trace.bin"))


def exercise(args, out):
    inputs = fig5(args.project)
    identities = [hashlib.sha256(inputs[k].replace(b"\r\n", b"\n")).digest()
                  for k in ("project.ini", "Model_00.xml", "Parameters_00.xml")]
    digest = hashlib.sha256(b"".join(identities)).hexdigest()
    require(digest == "101572385bb970abbb5d974d1d2be05114efb7b34179e1755b7332a622a989ec", "Unexpected model")
    start = time.time_ns() // 10**6
    with laboratory(args, inputs, "course-lab") as (proc, steps):
        home = steps.parent.resolve()
        states, prior = [], []
        try:
            for index, (name, count) in enumerate(zip(CHECKPOINTS, COUNTS)):
                item = checkpoint(steps, proc, name, "01-measure" if index == 0 else None)
                require(len(item["rows"]) == count and item["rows"][:len(prior)] == prior, f"Unexpected proof at {name}")
                prior = item["rows"]
                states.append(item)
            reference, mixed, paused, step, slow, fast, edit, weak, table, exported, opened = states
            require(reference["lab"]["run"] is None and not reference["count"]
                    and edit["lab"]["run"] is None and not edit["count"], "Read or edit counted as a run")
            require(mixed["lab"]["run"]["phase"] == step["lab"]["run"]["phase"] == "cancelled"
                    and paused["lab"]["run"]["phase"] == "paused"
                    and paused["lab"]["run"]["id"] == step["lab"]["run"]["id"]
                    and paused["lab"]["run"]["pid"] and mixed["count"] == step["count"] == 1, "Wrong step")
            require(slow["speed"] == 2 and fast["speed"] == 0, "Speeds not distinct")
            require(all(x["lab"]["run"]["phase"] == "completed" for x in (slow, fast, weak))
                    and table["lab"] == exported["lab"] == weak["lab"] and opened["lab"]["run"] is None,
                    "Unexpected terminal state")
            ids = [x["lab"]["run"]["id"] for x in [mixed, step, slow, fast, weak]]
            require(len(set(ids)) == 5 and all(valid_uuid(x) for x in ids), "Reused process identity")
            check_rows(prior, [[ids[1]], [ids[3], ids[2]], [ids[3], ids[4]], [ids[4]]], start)
            artifacts = [record(home, item, amp, ticks) for item, amp, ticks in
                         [(mixed, 1, 1), (step, 1, 1), (slow, 1, 3200), (fast, 1, 3200), (weak, .5, 3200), (opened, .5, 3200)]]
            require(all(a[:2] == b[:2] for a, b in zip(artifacts[2][2], artifacts[3][2])), "Changed time base")
            folder, columns, samples, _ = artifacts[4]
            dest = artifacts[5][0]
            require(folder != dest and dest.parent == home / "copies" and artifacts[4][1:] == artifacts[5][1:]
                    and weak["trace"] == opened["trace"] and opened["lab"]["project"] != weak["lab"]["project"],
                    "Did not reopen the independently exported experiment")
            require((folder / "reference.bin").read_bytes() == (artifacts[3][0] / "trace.bin").read_bytes()
                    and read(folder / "reference.json")["traceId"] == fast["trace"], "Pin did not use own fast calculation")
            csv_path, = home.glob("Report-*.csv")
            metadata = read(Path(str(csv_path) + ".metadata.json"))
            require(metadata["sha256"] == sha(csv_path) and metadata["columns"] == columns and
                    metadata["format"] == "NeuronLabCSV/1", "Inconsistent CSV description")
            source, copy = (read(p / "trace.json") for p in (folder, dest))
            for key in ("components", "units", "channelSettings"):
                require(metadata.get(key) == source.get(key) == copy.get(key), f"Changed {key}")
            with csv_path.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream)
                require(next(reader) == columns, "CSV labels")
                actual = [tuple(map(float, row)) for row in reader]
                require(actual == samples and all(math.isfinite(x) for row in actual for x in row), "CSV samples")
            (steps / "12-exit").touch(exist_ok=False)
            require(proc.wait(timeout=20) == 0, "Probe exit")
            report = dict(accepted=prior, sourceDigest=digest, observations=dict(zip(CHECKPOINTS, COUNTS)),
                          traces=[a[3] for a in artifacts], csvSha256=metadata["sha256"],
                          fixtureSha256=dict(driver=sha(args.driver), gui=sha(args.gui), console=sha(args.console)))
        finally:
            # Evidence here is test output only. No import into any personal diary.
            for image in steps.glob("*.png"):
                shutil.copyfile(image, out / image.name)
            log = home / "tests.log"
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
    require(b"course-lab" in args.driver.read_bytes(), "Rebuild the Qt laboratory driver with LabPracticeChecks.h")
    with tempfile.TemporaryDirectory(prefix="nm-course-") as tmp:
        out = Path(tmp) if args.out is None else args.out.resolve()
        if args.out:
            require(args.project != out and args.project not in out.parents, "Choose a separate output directory")
            out.mkdir(parents=True, exist_ok=False)
        report = exercise(args, out)
        text = json.dumps(report, indent=2, allow_nan=False)
        (out / "native-course.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
