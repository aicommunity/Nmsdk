"""Run from Nmsdk root. All solver and configuration files live in disposable copies."""

import concurrent.futures as cf
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

base = Path("Bin/Configs/StructTrainAutoPreset").resolve()
work = Path(os.environ.get("IRIS_WORK", "build/iris-repro")).resolve()
archive = Path.home() / ".codex/archives"
runtimes = {
    "old": archive / "golovnin-20261214/StructTrainAutoPreset/traces/runtime",
    **{
        k: archive / f"autopreset-validation-20261215/_work/validation/{k}/runtime"
        for k in ("I", "II", "III")
    },
    "head": Path("Bin/Platform/Win").resolve(),
}


# Portable archived builds can be supplied without the original lab directory tree.
for key in runtimes:
    override = os.getenv("IRIS_RUNTIME_" + key.upper())
    if override:
        runtimes[key] = Path(override).resolve()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def getexe(label):
    path = work / "tools" / label
    if not (path / "NeuroModelerConsole.exe").is_file():
        path.mkdir(parents=True, exist_ok=True)
        for f in runtimes[label].iterdir():
            if f.suffix.lower() == ".dll" or f.name == "NeuroModelerConsole.exe":
                shutil.copyfile(f, path / f.name)
    return path / "NeuroModelerConsole.exe"


def stages(path):
    out = []
    for f in sorted(
        path.glob("output_data*.txt"), key=lambda f: int(re.search(r"\d+", f.name)[0])
    ):
        rows = f.read_bytes().splitlines()
        answers = [int(x) for x in rows if x in (b"0", b"1")]
        graph = next(
            (
                list(map(int, l.split()[:10]))
                for l in rows
                if len(l.split()) >= 10 and l.split()[0].isdigit()
            ),
            None,
        )
        out.append(
            {
                "bits": "".join(map(str, answers)),
                "graph": graph,
                "fp": sum(x for i, x in enumerate(answers) if not 50 <= i < 100)
                if len(answers) == 150
                else None,
                "fn": sum(1 - x for x in answers[50:100])
                if len(answers) == 150
                else None,
            }
        )
    return out


def run(label, case="iris-mean", seconds=101, tag="1", save=True, src=None):
    exe = getexe(label)
    path = work / "out" / label / (case + "-" + tag)
    dest = path / "summary.json"
    if dest.exists():
        r = json.loads(dest.read_text())
        assert r["sha"] == sha(exe) and seconds == r["seconds"] and r["save"] == save
        for name in (
            "Model_00.xml",
            "Parameters_00.xml",
            "input_data.txt",
            "project.ini",
        ):
            file = (src or base / case) / name
            if file.exists():
                assert r["files"].get(name) == sha(file), (
                    f"Changed input {file}. Use a fresh IRIS_WORK directory."
                )
        return r
    shutil.copytree(
        src or base / case,
        path,
        ignore=shutil.ignore_patterns(
            "output_data*", "History.xml", "EventsLog", "summary.json", "*.log"
        ),
    )
    cmd = [
        str(exe),
        "--config",
        str(path / "project.ini"),
        "--start-calc",
        "--calc-time",
        str(seconds),
        "--exit-after-calc",
    ] + ["--save-project"] * save
    data = {
        "label": label,
        "case": case,
        "tag": tag,
        "sha": sha(exe),
        "seconds": seconds,
        "save": save,
        "files": {f.name: sha(f) for f in path.glob("*") if f.is_file()},
    }
    t = time.monotonic()
    print(label, case, tag, data["sha"][:10], "start", flush=True)
    with (path / "console.log").open("wb") as log:
        data["exit"] = subprocess.run(
            cmd,
            cwd=exe.parent,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=max(1800, seconds * 60),
            check=True,
        ).returncode
    assert data["exit"] == 0, path / "console.log"
    data.update(elapsed=time.monotonic() - t, stages=stages(path))
    dest.write_text(json.dumps(data, indent=1))
    print(
        label,
        case,
        tag,
        data["exit"],
        round(data["elapsed"], 2),
        [(len(s["bits"]), s["fp"], s["fn"]) for s in data["stages"]],
        flush=True,
    )
    return data


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(5) as pool:
        list(pool.map(run, sys.argv[1:]))
