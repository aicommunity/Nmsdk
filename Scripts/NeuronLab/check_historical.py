"""Check six historical projects against an unpacked Windows 1.2.4.0 baseline.

Run with two Bin directories. Each contains Platform/Win/NeuroModelerConsole.exe,
Configs and runtime libraries. Only temporary copies are executed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zlib

import numpy as np


NEURONS = ("CableNeuronMulti_Lengths_ver94", "CableNeuronMulti_ver101_Nsyn",
           "N02Tree", "N02Long", "N02Six")


def load(path):
    return json.loads(path.read_bytes())


def run(src, work, name, project, ticks, keys, validate):
    folder = work / name
    shutil.copytree(src / "Configs" / project.parent, folder)
    exe = work / "Win/NeuroModelerConsole.exe"
    ini = folder / project.name
    env = dict(os.environ, TMP=str(folder), TEMP=str(folder), NMSDK_LAB_HOME=str(folder / "home"),
               APPDATA=str(folder / "settings"), LOCALAPPDATA=str(folder / "local"),
               USERPROFILE=str(folder / "profile"))
    options = dict(cwd=exe.parent, env=env, capture_output=True, timeout=420,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if validate:
        check = subprocess.run([exe, "--check-config", ini], **options)
        if (check.returncode not in (0, 2) or b"Errors: 0" not in check.stdout
                or b"Configuration is VALID" not in check.stdout):
            raise RuntimeError(name, check.stdout[-500:], check.stderr[:500])
    out = folder / "measurement"
    out.mkdir()
    env.update(NMSDK_LAB_OUTPUT=str(out), NMSDK_LAB_KEYS="|".join(keys))
    proc = subprocess.run([exe, "-c", ini, "--neuron-lab"],
                          input=f"{ticks} 0\nstop\n".encode(), **options)
    if proc.returncode:
        raise RuntimeError(name, proc.returncode, proc.stderr[-500:])
    columns = load(out / "trace.json")["columns"]
    data = (out / "trace.bin").read_bytes()
    if len(data) != ticks * len(columns) * 8 or len(columns) <= 2:
        raise ValueError(f"{name}: incomplete measurement")
    return columns, data


def main(baseline, candidate, root):
    for src, label in [(baseline, "before"), (candidate, "after")]:
        shutil.copytree(src / "Platform/Win", root / label / "Win")
    cfg = baseline / "Configs"
    catalog = load(cfg / "NeuronLab/catalog.json")
    projects = {p["name"]: p for p in catalog["projects"]}
    for name in (*NEURONS, "Legacy-XOR"):
        if name == "Legacy-XOR":
            project = Path("SpikeSamples/StructTrain/XOR/Project.ini")
            xml = ET.parse(cfg / project.parent / "Model_00.xml")
            outputs = [e.text + ".Output" for e in xml.findall("./Model/Links/elem/Item")
                       if e.get("Name") == "Output"]
            keys = list(dict.fromkeys(outputs + ["Classifier.OrNeuron1.Output",
                                                 "Classifier.OrNeuron1.Soma1.OutputPotential"]))
            ticks = 1200
        else:
            p = projects[name]
            project = Path("SpikeSamples/NM-Neurons") / p["path"]
            ticks = p["ticks"]
            keys = p["columns"]
        before = run(baseline, root / "before", name, project, ticks, keys, False)
        after = run(candidate, root / "after", name, project, ticks, keys, True)
        if before != after:
            raise ValueError(f"{name}: changed columns or non-identical binary trace")
        columns, raw = after
        if name in NEURONS:
            path = cfg / "NeuronLab/References" / (name + ".dat")
            ref = np.frombuffer(zlib.decompress(path.read_bytes()[4:]), "<f8")
            ref = ref.reshape(ticks, len(keys) + 2)
            observed = np.frombuffer(raw, "<f8").reshape(ticks, len(columns))
            np.testing.assert_allclose(observed[:, :2], ref[:, :2], rtol=0, atol=1e-14)
            np.testing.assert_array_equal(observed[:, [columns.index(k) for k in keys]], ref[:, 2:])
        print(name, ticks, len(columns) - 2, hashlib.sha256(raw).hexdigest(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        main(args.baseline.resolve(), args.candidate.resolve(), Path(temp))
