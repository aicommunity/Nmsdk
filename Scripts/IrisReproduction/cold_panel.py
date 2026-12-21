"""Independent NNeuronLearner training from one segment per input. Run from Nmsdk."""

import argparse
import concurrent.futures
import csv
import json
import math
import os
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from check import base, getexe, sha, work
from cold import cases

out = Path("Reports/StructTrainClassic/IrisColdPanel")
profiles = ("current", "order", "historical")
panel = [str(x) for x in cases[3:] + cases[1:3] + cases[:1]]
patterns = [
    [float(v) for v in x.split()]
    for x in (base / "epoch-51-61/input_data.txt").read_text("ascii").splitlines()
]
assert len(patterns) == 150
limits = {
    r["key"]: math.ceil((int(r["III_iterations"]) + 2) / 1.5)
    for r in csv.DictReader(
        (out.parent / "EremenkoReproduction/cold.csv").open(encoding="utf-8-sig")
    )
}
xmls = ("Model_00.xml", "Parameters_00.xml")
params = "Model/Components/Subject/Parameters"


def pattern(key):
    if key == "mean":
        return [(x + y) / 2 for x, y in zip(patterns[50], patterns[60])]
    return patterns[int(key) - 1]


def prepare(key, mode):
    original = base / ("learner-" + key)
    name = f"{key}-{profiles[mode]}"
    target = work / "inputs" / name
    target.mkdir(parents=True, exist_ok=True)
    for f in ("project.ini", "Interface.xml"):
        shutil.copyfile(original / f, target / f)
    xs = pattern(key)
    for f in xmls:
        tree = ET.parse(original / f)
        par = tree.find(params)
        if f == xmls[1]:
            assert list(map(float, par.findtext("InputPattern").split())) == xs
        for tag in ("DendriteLength", "NumSynapse"):
            assert par.findtext(tag).split() == ["1"] * 5
        for tag, v in {
            "IsNeedToTrain": 1,
            "CalculateMode": 0,
            "ExperimentMode": 0,
            "ExperimentNum": 0,
            "SpikesFrequency": 1.5,
            "Delay": 0.1,
            "FixedLTZThreshold": 0.0115,
            "TrainingLTZThreshold": 100,
            "SynapseResistanceStep": 1e9,
            "UseAutoPreset": 0,
        }.items():
            assert float(par.findtext(tag, "0")) == v, (key, tag)
        par.find("InputPattern").text = "\n".join(format(x, ".17g") for x in xs)
        assert par.find("HistoricalCompatibility") is None
        ET.SubElement(
            par, "HistoricalCompatibility", par.find("ExperimentNum").attrib
        ).text = str(mode)
        ET.indent(tree, space="\t")
        tree.write(target / f, encoding="utf-8")
    return target


def execute(task, extra=None):
    label, key, mode, folder, seconds = task
    exe = work / "tools" / label / "NeuroModelerConsole.exe"
    src = {f.name: sha(f) for f in folder.iterdir() if f.is_file()}
    path = work / "out" / label / folder.name
    dest = path / "measurement.json"
    if dest.exists():
        r = json.loads(dest.read_bytes())
        assert (r["source"], r["sha"], r["limit"]) == (src, sha(exe), seconds)
        return
    shutil.copytree(folder, path)
    env = os.environ.copy()
    if extra:
        env.update(extra)
    if label != "head":
        env.update(
            IRIS_TRAIN_TRACE=str(path / "history.csv"),
            IRIS_STOP_TRACE=str(path / "stop.csv"),
        )
    cmd = [
        str(exe),
        "--config",
        str(path / "project.ini"),
        "--start-calc",
        "--calc-time",
        str(seconds),
        "--exit-after-calc",
        "--save-project",
    ]
    before = time.monotonic()
    print("start", label, folder.name, flush=True)
    with (path / "console.log").open("wb") as stream:
        subprocess.run(
            cmd,
            cwd=exe.parent,
            env=env,
            stdout=stream,
            stderr=subprocess.STDOUT,
            timeout=3600,
            check=True,
        )
    elapsed = time.monotonic() - before
    tree = ET.parse(path / xmls[0])
    par = tree.find(params)
    dims = [
        int(x)
        for tag in ("DendriteLength", "NumSynapse")
        for x in par.findtext(tag).split()
    ]
    obj = {
        "key": key,
        "mode": mode,
        "sha": sha(exe),
        "source": src,
        "limit": seconds,
        "elapsed": round(elapsed, 3),
        "D": dims[:5],
        "S": dims[5:],
        "finished": par.findtext("IsNeedToTrain") == "0",
        "stored_mode": par.findtext("HistoricalCompatibility"),
    }
    dest.write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")
    print(
        "done",
        label,
        folder.name,
        obj["finished"],
        obj["stored_mode"],
        dims,
        (path / "stop.csv").read_text().split(",")[:3]
        if (path / "stop.csv").exists()
        else "",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--keys", nargs="+", choices=panel, default=panel)
    parser.add_argument(
        "--modes", nargs="+", type=int, choices=[0, 1, 2], default=[2, 1, 0]
    )
    parser.add_argument(
        "--tools", nargs="+", choices=["head", "panel"], default=["head", "panel"]
    )
    args = parser.parse_args()
    assert "IRIS_WORK" in os.environ
    assert sha(getexe("head")) == sha(Path("Bin/Platform/Win/NeuroModelerConsole.exe"))
    jobs = []
    for key in args.keys:
        for mode in args.modes:
            folder = prepare(key, mode)
            for label in args.tools:
                assert (work / "tools" / label / "NeuroModelerConsole.exe").is_file()
                jobs.append((label, key, mode, folder, limits[key]))
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(execute, jobs))


if __name__ == "__main__":
    main()
