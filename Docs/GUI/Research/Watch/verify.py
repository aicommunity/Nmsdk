"""Replay the fixed Watch corpus with the Release --watch GUI probe. Python 3.10+."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


HERE = Path(__file__).resolve().parent
BIN = HERE.parents[3] / "Bin"


def read_csv(file):
    with (HERE / file).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream, delimiter=";"))[1:]


def digest(rows):
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def prepare_sections(output):
    qt = read_csv("qt.csv")
    old = read_csv("legacy.csv")
    sections = {int(r[0]): (r[1], r[2]) for r in qt}
    expected = {}
    for row in old:
        key = int(row[0])
        sections[key] = (row[1], "UWatchForm")
        expected.setdefault(key, []).append(
            [*row[2:11], int(row[11]), int(row[12]), row[13], row[-1] == "Да"]
        )
    for key, (relative_path, _) in sections.items():
        matches = list(BIN.glob(relative_path))
        if len(matches) != 1:
            raise ValueError(f"{key}: expected one match for {relative_path}, found {len(matches)}")
        shutil.copyfile(matches[0], output / f"{key}.xml")
    index = [[key, sections[key][1]] for key in sorted(sections)]
    (output / "sections.json").write_text(json.dumps(index), encoding="utf-8")
    return qt, expected


def run_probe(executable, runtime, output, switch=None):
    # Keep profiles, the loaded model and any files written on startup in a new directory.
    stage = output / "Bin/Platform/Win"
    stage.mkdir(parents=True)
    target = stage / executable.name
    shutil.copyfile(executable, target)
    for file in runtime.iterdir():
        if file.is_file() and file.suffix.lower() in (".ini", ".conf"):
            data = file.read_bytes().replace(b"AutoexecLastProjectFlag=1", b"AutoexecLastProjectFlag=0")
            (stage / file.name).write_bytes(data)
        if file.name == "Styles" and file.is_dir():
            shutil.copytree(file, stage / file.name)
    model = output / "Bin/Configs/Test"
    sample = {None: "NM-Neurons/Article2022/Fig5", "close": "STDP/STDP-Simple-01",
              "create": "NM-AfferentNeurons/NM-AN-00-AfferentModelComparation"}[switch]
    shutil.copytree(BIN / "Configs/SpikeSamples" / sample, model)
    env = dict(os.environ, NMSDK_DESIGN_CHECK="1",
               QT_QPA_PLATFORM="offscreen", LAYOUT_OUT=output.as_posix(), LAYOUT_FIXED_SCALE="1",
               NMSDK_LAB_HOME=str(output / "Lab"), NMSDK_TRAINING_USER_DIR=str(output / "Training"))
    env["PATH"] = str(runtime) + os.pathsep + env["PATH"]
    if env.get("QT_ROOT"):
        qt = Path(env["QT_ROOT"])
        env["PATH"] = str(qt / "bin") + os.pathsep + env["PATH"]
        env["QT_PLUGIN_PATH"] = str(qt / "plugins")
    env.pop("NMSDK_WATCH_SWITCH", None)
    env.pop("NMSDK_WATCH_ARCHIVE", None)
    if switch:
        env["NMSDK_WATCH_SWITCH"] = switch
    else:
        env["NMSDK_WATCH_ARCHIVE"] = "1"
    with (output / "probe.log").open("wb") as stream:
        subprocess.run([target, "--scenario", "designer", "--config", model / "project.ini"],
                       cwd=stage, env=env, stdout=stream, stderr=subprocess.STDOUT,
                       timeout=600, check=True)


def check_observations(output, qt, expected):
    results = (output / "observed.jsonl").read_text(encoding="utf-8").splitlines()
    data = {r["key"]: r for r in map(json.loads, results)}
    if len(data) != len(results) or len(data) != len(qt) + len(expected):
        raise ValueError("Missing or repeated sections")
    for key, _, area, count, checksum, *_ in qt:
        for phase in ("read", "restored"):
            rows = data[int(key)][phase]
            if len(rows) != int(count) or digest(rows) != checksum:
                raise ValueError(f"{key} {area} {phase}: bindings changed")
    for key, reference in expected.items():
        if data[key]["legacy"] != reference:
            raise ValueError(f"{key}: legacy rows changed")
    summary = {"legacy_sections": len(expected), "legacy_rows": sum(map(len, expected.values())),
               "named_candidates": sum(r[-1] for rows in expected.values() for r in rows),
               "qt_sections": len(qt), "qt_bindings": sum(int(r[3]) for r in qt)}
    if tuple(summary.values()) != (97, 990, 173, 489, 3187):
        raise ValueError(f"Corpus changed: {summary}")
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path, help="WatchChannelChecks.exe built with --watch")
    parser.add_argument("output", type=Path, help="new directory outside the source tree")
    parser.add_argument("--runtime", type=Path, help="directory with the Release DLLs and INI files")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    qt, expected = prepare_sections(output)
    exe = args.executable.resolve()
    runtime = (args.runtime or args.executable.parent).resolve()
    for mode in ("close", "create"):
        run_probe(exe, runtime, output / mode, mode)
        fresh = output / mode / "Bin/Configs/Independent/Interface.xml"
        if not fresh.is_file() or b"UWatchForm" in fresh.read_bytes():
            raise ValueError(f"{mode}: new project inherited the legacy layout")
    run_probe(exe, runtime, output)
    check_observations(output, qt, expected)


if __name__ == "__main__":
    main()
