"""Train #51 from one segment. Use only its own saved state to start the #61 file protocol."""

import argparse
import os
import re
import shutil
import xml.etree.ElementTree as ET

from check import base, run, work

xmls = ("Model_00.xml", "Parameters_00.xml")
original = (base / "epoch-51-61/input_data.txt").read_text("ascii").splitlines()
assert len(original) == 150


def delays(i, rounded):
    if not rounded:
        return original[i - 1].split()
    return [f"{float(t):.4f}" for t in original[i - 1].split()]


def setup(tag, order, period):
    for key, on in [("IRIS_SOMA_FIRST", order), ("IRIS_WINDOW_1333", period == 1333)]:
        os.environ.pop(key, None)
        if on:
            os.environ[key] = "1"
    (work / "trace").mkdir(exist_ok=True, parents=True)
    os.environ["IRIS_TRAIN_TRACE"] = str(work / "trace" / (tag + ".csv"))


def shadow(name, source, pattern, rounded, tests=0):
    dest = work / "inputs" / name
    dest.mkdir(exist_ok=True, parents=True)
    for filename in ["project.ini", "Interface.xml", "README.md"]:
        if (source / filename).is_file():
            shutil.copyfile(source / filename, dest / filename)
    for filename in xmls:
        tree = ET.parse(source / filename)
        params = tree.find("Model/Components/Subject/Parameters")
        params.find("InputPattern").text = "\n".join(delays(pattern, rounded))
        if tests:
            assert params.findtext("IsNeedToTrain") == "0"
            assert params.findtext("LTZThreshold") == "0.0115"
            params.find("IsNeedToTrain").text = "1"
            params.find("AdditionalInputPattern").text = params.findtext("InputPattern")
            for k, v in [("ExperimentMode", "1"), ("ExperimentNum", "2")]:
                item = params.find(k)
                params.remove(item)
                item.text = v
                params.append(item)
        tree.write(dest / filename, encoding="utf8")
    if tests:
        # Keep the last object even in the abbreviated training-only test.
        lines = [" ".join(delays(i, rounded)) for i in range(151 - tests, 151)]
        (dest / "input_data.txt").write_bytes("\r\n".join(lines).encode("ascii"))
    return dest


def shape(path):
    params = ET.parse(path / "Model_00.xml").find("Model/Components/Subject/Parameters")
    assert params.findtext("IsNeedToTrain") == "0", path
    return [
        int(x)
        for k in ("DendriteLength", "NumSynapse")
        for x in params.findtext(k).split()
    ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--modern", action="store_true")
    parser.add_argument("--modern-seed", action="store_true")
    parser.add_argument("--old-seed-only", action="store_true")
    parser.add_argument("--rounded", action="store_true")
    parser.add_argument("--period", type=int, choices=[1333, 1334], default=1334)
    parser.add_argument("--tests", type=int, choices=[1, 150], default=1)
    parser.add_argument("--cold", type=int, choices=[51, 61], default=51)
    args = parser.parse_args()
    name = args.name
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
        parser.error("Use a single experiment ID, without directory names.")
    if sum((args.modern, args.modern_seed, args.old_seed_only)) > 1:
        parser.error("Specify at most one traversal override.")
    # check.run reuses identical cached input files. Include all environment
    # options in a separate case key, since they do not occur in the XML.
    config = work / "options" / (name + ".txt")
    config.parent.mkdir(parents=True, exist_ok=True)
    spec = repr(vars(args))
    if config.exists() and config.read_text("utf8") != spec:
        parser.error(
            "The ID already has different settings. Use a new IRIS_WORK or a new ID."
        )
    if not config.exists() and (work / "out/training" / (name + "-cold-1")).exists():
        parser.error("Untracked run found. Use a fresh IRIS_WORK.")
    config.write_text(spec, encoding="utf8")
    tag = name + "-cold"
    setup(tag, not (args.modern or args.modern_seed), args.period)
    src = shadow(tag, base / f"learner-{args.cold}", args.cold, args.rounded)
    run("training", tag, 25, src=src)
    path = work / "out/training" / (tag + "-1")
    print(name, "cold", shape(path), flush=True)
    if args.cold == 61:
        return
    setup(name, not (args.modern or args.old_seed_only), args.period)
    src = shadow(name, path, 61, args.rounded, args.tests)
    seconds = (14 * (5 + args.tests) * args.period + 14) / 2000
    data = run("training", name, seconds, src=src, save=False)
    print([x["graph"] for x in data["stages"]], flush=True)


if __name__ == "__main__":
    main()
