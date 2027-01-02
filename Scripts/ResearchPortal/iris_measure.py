"""Independent, read-only comparison of native Iris2022 and console observations."""
import argparse
import json
from pathlib import Path
import re
from uuid import UUID

from iris_protocol import (ARCHIVE, CATALOG, CONTROL, FILES, PROFILE, PROFILE_SHA, RECORDS_SHA,
                           digest, fields, read_json, require, structure, verify)

HEADER = "Структура нейрона, при которой происходит распознавание:"
RESPONSES = "Результаты распознавания:"
NAMES = [f"output_data{i}.txt" for i in range(1, 15)]


def compare(rows, reference):
    require(len(rows) == 14, "Expected 14 stages")
    series = []
    for i, (row, archived) in enumerate(zip(rows, reference["stages"]), 1):
        prefix = f"Iris2022 stage {i}"
        require(isinstance(row, dict) and set(row) == {"D", "S", "bits"}, f"{prefix}: fields")
        structure(row, prefix)
        bits = row["bits"]
        require(type(bits) is str and re.fullmatch("[01]{150}", bits), f"{prefix}: incomplete answers")
        for key in ("bits", "D", "S"):
            for j, (actual, expected) in enumerate(zip(row[key], archived[key]), 1):
                require(actual == expected, f"{prefix}: {key} {j} received {actual}, expected {expected}")
        fp = sum(b == "1" and not 51 <= j <= 100 for j, b in enumerate(bits, 1))
        fn = sum(b == "0" and 51 <= j <= 100 for j, b in enumerate(bits, 1))
        fields(archived, prefix, errors=fp+fn, fp=fp, fn=fn, response51=int(bits[50]), response61=int(bits[60]))
        series.append("|".join((",".join(map(str, row["D"])), ",".join(map(str, row["S"])), bits))+"\n")
    actual_sha = digest("".join(series).encode("ascii"))
    require(actual_sha == RECORDS_SHA, "Unrecognized record series")
    return dict(recordsSha256=actual_sha, decisions=2100, structures=140,
                publishedErrors=reference["publishedErrors"], first61=6, lost51=9,
                equalTotals=reference["equalTotals"])


def read_console(data, name):
    lines = data.decode("utf-8").replace("\r\n", "\n").split("\n")
    require(len(lines) == 154 and lines[-1] == "" and lines[0] == HEADER and lines[2] == RESPONSES,
            f"{name}: truncated stage or incorrect headers")
    require(re.fullmatch(r"(?:[1-9][0-9]*\t){10}", lines[1]), f"{name}: expected ten integers")
    values = list(map(int, lines[1].split()))
    require(all(line in ("0", "1") for line in lines[3:-1]), f"{name}: non-binary response")
    return dict(D=values[:5], S=values[5:], bits="".join(lines[3:-1]))


def console(project, reference):
    require({p.name for p in project.glob("output_data*.txt")} == set(NAMES), "Missing or unexpected output")
    inputs = {k: (project/k).read_bytes() for k in FILES}
    require(digest(b"\0".join(v.replace(b"\r\n", b"\n") for v in inputs.values())) == PROFILE_SHA,
            "Wrong initial files, row order or compatibility")
    outputs = {k: (project/k).read_bytes() for k in NAMES}
    rows = [read_console(data, name) for name, data in outputs.items()]
    return dict(actor="console", profileSha256=PROFILE_SHA,
                inputs={k: digest(v) for k, v in inputs.items()}, outputs={k: digest(v) for k, v in outputs.items()},
                **compare(rows, reference))


def dispatcher(folder, reference):
    progress = console(folder / "Iris2022", reference)
    request = read_json(folder / "request.json", "request")
    receipt = read_json(folder / "receipt.json", "receipt")
    # Match the saved C++ job, not just the numerical output of a console run.
    def valid_id(value):
        if not isinstance(value, str):
            return False
        try:
            key = UUID(value)
        except ValueError:
            return False
        return key.int != 0 and str(key) == value

    command = request.get("command")
    created = request.get("createdMs")
    require(len(request) == 8 and isinstance(created, str) and
            re.fullmatch("[1-9][0-9]{0,18}", created) and int(created) < 2**63, "Invalid job timestamp or fields")
    require(isinstance(command, dict) and len(command) == 4 and valid_id(folder.name) and
            (command.get("after") == "" or valid_id(command.get("after")) and command["after"] != folder.name),
            "Invalid command or previous series")
    fields(request, "job", version=1, seconds=1462, actor="browser", profileSha256=PROFILE_SHA, inputs=progress["inputs"])
    fields(command, "command", action="irisStart", command=folder.name)
    request_sha = digest((folder / "request.json").read_bytes())
    started = read_json(folder / "started.json", "started")
    require(started == {"requestSha256": request_sha}, "Invalid start record")
    require(len(receipt) == 7 and isinstance(receipt.get("stages"), list), "Invalid receipt fields")
    fields(receipt, "receipt", version=1, id=folder.name, state="completed", partial=0,
           requestSha256=request_sha, files=progress["outputs"])
    for value in (request.get("engineSha256"), command.get("queue")):
        require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "Invalid binding")
    require(compare(receipt["stages"], reference)["recordsSha256"] == progress["recordsSha256"], "Wrong receipt")
    progress.update(actor="browser", runId=folder.name, engineSha256=request["engineSha256"],
                    requestSha256=request_sha, receiptSha256=digest((folder / "receipt.json").read_bytes()))
    return progress


def read_list(path):
    def unique(items):
        require(len(dict(items)) == len(items), f"{path.name}: duplicate field")
        return dict(items)
    obj = json.loads(path.read_bytes(), object_pairs_hook=unique)
    require(isinstance(obj, list), f"{path.name}: expected rows")
    return obj


def gui(folder, reference):
    progress = read_json(folder/"progress.json", "progress")
    fields(progress, "progress", version=1, profile="Iris2022", protocol=4, compatibility=2)
    require(re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{3}", progress["runId"]), "Invalid GUI run ID")
    checks = progress["checkpoints"]
    require(isinstance(checks, list) and len(checks) == 16, "Expected 16 checkpoints")
    fields(checks[0], "first step", name="primary", stage=0, checks=0, history=1,
           state="paused", primaryIterations=1)
    fields(checks[1], "first answer", name="first-answer", stage=0, checks=1, history=27,
           state="paused", primaryIterations=22, firstBit=0)
    history = read_list(folder / "training.json")
    saved = read_json(CONTROL, "control")
    require(len(history) == len(saved["training"]) == 92, "Expected all training steps")
    for n, (row, previous) in enumerate(zip(history, saved["training"]), 1):
        structure(row, f"GUI step {n}")
        require(set(row) == {"D", "S", "time"} and row["D"] == previous["D"] and row["S"] == previous["S"] and
                type(row["time"]) in (int, float) and abs(row["time"] - previous["time"]) < 1e-8,
                f"GUI step {n}: structure or model time")
    observed = read_list(folder/"observed.json")
    require(len(observed) == 14, "Expected 14 observed stages")
    rows = []
    for i, row in enumerate(observed, 1):
        ref = reference["stages"][i-1]
        point = checks[i+1]
        fields(point, f"pause {i}", name=f"stage{i:02}", stage=i, checks=150*i, history=22+5*i,
               state="complete" if i == 14 else "paused", primaryIterations=22, fp=ref["fp"], fn=ref["fn"],
               errors=ref["errors"], response51=ref["response51"], response61=ref["response61"])
        fields(row, f"stage {i}", epoch=i, errors=ref["errors"], fp=ref["fp"], fn=ref["fn"],
               **{"51": ref["response51"], "61": ref["response61"]})
        require(isinstance(row["bits"], list) and all(type(b) is int and b in (0, 1) for b in row["bits"]),
                f"GUI stage {i} invalid response")
        rows.append(dict(D=row["D"], S=row["S"], bits="".join(map(str, row["bits"]))))
    for field in ("modelSeconds", "trainingSeconds"):
        require(type(checks[-1][field]) in (float, int) and abs(checks[-1][field] - saved[field]) < 1e-8,
                "Invalid final model clock")
    data = {n: digest((folder / n).read_bytes()) for n in ("progress.json", "observed.json", "training.json")}
    return dict(actor="gui", runId=progress["runId"], trainingSteps=92, pauses=15, files=data,
                modelSeconds=checks[-1]["modelSeconds"], trainingSeconds=checks[-1]["trainingSeconds"],
                **compare(rows, reference))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("console", "gui", "dispatcher"):
        parser.add_argument("--"+name, type=Path, action="append", default=[])
    args = parser.parse_args()
    require(any(vars(args).values()), "Specify at least one experiment")
    reference = verify(PROFILE, CATALOG, ARCHIVE, CONTROL)
    cases = [(fn, path) for fn in (console, gui, dispatcher) for path in getattr(args, fn.__name__)]
    require(len({path.resolve() for _, path in cases}) == len(cases), "Duplicate experiment directory")
    print(json.dumps([fn(path, reference) for fn, path in cases], indent=2))


if __name__ == "__main__":
    main()
