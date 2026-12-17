"""Independent cold-start checks and cross-loads using the standard console."""

import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from check import base, run, work

cases = ["mean", 51, 61, 22, 37, 45, 60, 64, 84, 90, 111, 129, 134]


def previous():
    return {
        r["name"]: r
        for r in json.loads(
            Path("Reports/StructTrainAutoPreset/measurements.json").read_text("utf8")
        )
    }


def cold(label, key, repeat=1):
    test = "learner-" + str(key)
    ref = previous()[test + "-r1"]
    res = run(label, test, 22 if key == "mean" else ref["seconds"], tag=str(repeat))
    assert not res["exit"]
    path = work / "out" / label / (test + "-" + str(repeat))
    m = ET.parse(path / "Model_00.xml")
    subj = m.find("Model/Components/Subject")
    v = subj.find("Parameters")
    assert v.findtext("IsNeedToTrain") == "0"
    dims = [
        int(x) for k in ["DendriteLength", "NumSynapse"] for x in v.findtext(k).split()
    ]
    for j, n in enumerate(dims[:5], 1):
        segs = [
            s
            for s in subj.find("Components/Neuron/Components")
            if s.tag.startswith(f"Dendrite{j}_")
        ]
        assert len(segs) == n
        assert (
            sum(
                s.tag.startswith("ExcSynapse")
                for s in subj.find(
                    f"Components/Neuron/Components/Dendrite{j}_{n}/Components"
                )
            )
            == dims[4 + j]
        )
    print(
        "cold",
        key,
        repeat,
        dims,
        "archive",
        ref["dendrites"] + ref["synapses"],
        flush=True,
    )
    return dims


def crossload(label, reader, repeat=1):
    path = work / "out" / label / ("learner-mean-" + str(repeat))
    dest = work / "cross" / label / str(repeat)
    if not dest.exists():
        dest.mkdir(parents=True)
        for item in (
            "project.ini",
            "Model_00.xml",
            "Parameters_00.xml",
            "Interface.xml",
            "README.md",
        ):
            shutil.copyfile(path / item, dest / item)
        shutil.copyfile(base / "iris-mean/input_data.txt", dest / "input_data.txt")
        for f in ("Model_00.xml", "Parameters_00.xml"):
            p = dest / f
            text = p.read_text(encoding="utf-8-sig")
            for k, v in {
                "IsNeedToTrain": 0,
                "ExperimentMode": 1,
                "ExperimentNum": 1,
                "LTZThreshold": 0.0115,
            }.items():
                text, count = re.subn(
                    "(<" + k + " [^>]+>).*?(</" + k + ">)",
                    lambda a, v=v: a[1] + str(v) + a[2],
                    text,
                    count=1,
                )
                assert count, k
            text = re.sub(
                r"(<ExperimentNum [^>]+>.*?</ExperimentNum>)(\s*)(<ExperimentMode [^>]+>.*?</ExperimentMode>)",
                r"\3\2\1",
                text,
            )
            p.write_text(text, "utf8")
    return run(reader, "from-" + label, 101, tag=str(repeat), src=dest, save=False)


if __name__ == "__main__":
    for i in range(1, int(sys.argv[2]) + 1):
        for key in cases:
            cold(sys.argv[1], key, i)
