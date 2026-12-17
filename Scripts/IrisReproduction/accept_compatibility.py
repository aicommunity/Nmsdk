"""Cross-check raw output from the production console, real Qt session and archive."""

import argparse
import csv
import json
from pathlib import Path

from check import sha, stages
from compatibility import cases, prepare, root, verify


def load(file):
    return json.loads(file.read_bytes())


def inspect_console(directory, name):
    path = directory / "out" / "head" / (name + "-1")
    summary = load(path / "summary.json")
    assert summary["case"] == name and summary["exit"] == 0
    assert summary["sha"] == sha(directory / "tools/head/NeuroModelerConsole.exe")
    assert summary["seconds"] == cases[name][2] and not summary["save"]
    for filename in (
        "Model_00.xml",
        "Parameters_00.xml",
        "input_data.txt",
        "project.ini",
    ):
        assert summary["files"][filename] == sha(root / name / filename)
    answers = stages(path)
    assert answers == summary["stages"]
    verify(name, answers)
    return summary


def collect(directory, job, native):
    assert not load(directory / "result.json")["issues"]
    assert (directory / "events.txt").read_text(encoding="utf-8").splitlines()[
        -1
    ] == "PASS"
    history = load(directory / "training.json")
    records = load(directory / "observed.json")
    full = job == "eremenko-full"
    primary = 22 if full else 30
    assert len(history) == (92 if full else 30)
    for index in range(3):
        archive = load(directory / f"roundtrip{index}" / "experiment.json")
        assert archive["complete"] and archive["stages"] == records
        assert archive["irisTraces"] == 150 * len(records)
        assert archive["study"]["primaryIterations"] == primary
        assert not archive["study"]["partial"]
        assert abs(archive["seconds"] - len(history) * 0.6665) < 1e-8
        assert (
            abs(archive["study"]["modelSeconds"] - (1460.975 if full else 119.97))
            < 1e-8
        )
    for a, b in zip(records, native["stages"], strict=True):
        assert a["D"] + a["S"] == b["graph"]
        assert "".join(map(str, a["bits"])) == b["bits"]
        assert (a["fp"], a["fn"]) == (b["fp"], b["fn"])
    assert history[0]["D"] == history[0]["S"] == [1] * 5
    assert history[-1]["D"] + history[-1]["S"] == native["stages"][-1]["graph"]
    if job == "eremenko-full":
        with Path("Reports/StructTrainClassic/EremenkoTraining/iterations.csv").open(
            encoding="utf-8-sig"
        ) as stream:
            previous = [
                r
                for r in csv.DictReader(stream)
                if r["run"] in {"all150-cold", "all150"}
            ]
        assert len(history) == len(previous) == 92
        for i, (row, old) in enumerate(zip(history, previous), 1):
            for key in ("D", "S"):
                assert row[key] == list(map(int, old[key].split())), (i, row, old)
    print(
        job,
        len(history),
        "training iterations,",
        len(records) * 150,
        "GUI/console decisions match",
    )
    return {
        "profile": native["case"],
        "consoleSHA256": native["sha"],
        "inputSHA256": native["files"]["input_data.txt"],
        "primaryIterations": primary,
        "trainingSeconds": round(archive["seconds"], 6),
        "modelSeconds": archive["study"]["modelSeconds"],
        "training": history,
        "stages": [
            {
                "stage": i,
                "D": e["graph"][:5],
                "S": e["graph"][5:],
                "fp": e["fp"],
                "fn": e["fn"],
                "bits": e["bits"],
            }
            for i, e in enumerate(native["stages"], 1)
        ],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("console", type=Path, help="IRIS_WORK with both native runs")
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--full", type=Path, help="Directory of the eremenko-full GUI test"
    )
    cli.add_argument(
        "--mean", type=Path, help="Directory of the eremenko-mean GUI test"
    )
    args = cli.parse_args()
    if not (args.full or args.mean):
        cli.error("Supply --full, --mean or both")
    prepare()
    for gui, job, name in [
        (args.full, "eremenko-full", "Iris2022"),
        (args.mean, "eremenko-mean", "IrisMean2022"),
    ]:
        if not gui:
            continue
        data = collect(gui, job, inspect_console(args.console, name))
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / (name + ".json")).write_bytes(
            (json.dumps(data, indent=1) + "\n").encode()
        )
