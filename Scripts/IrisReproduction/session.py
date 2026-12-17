"""Replay the installed Mean4 profile in the genuine interactive training session."""

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

from check import work
from install import root
from transfer import answers
from variant import build

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--probe",
        type=Path,
        default=build / "runtime/Release/StructuralSessionProbeHistory.exe",
    )
    args = parser.parse_args()
    directory = work / "interactive/replay-mean"
    shutil.copytree(root / "Mean4", directory)
    result = directory / "native.jsonl"
    env = dict(
        os.environ,
        NMSDK_STRUCTURAL_PROBE=str(result),
        NMSDK_NATIVE_PROTOCOL="1",
        NMSDK_SUBJECT="Subject",
    )
    env["PATH"] = os.pathsep.join(
        [str(Path("Bin/Platform/Win").resolve()), env["PATH"]]
    )
    with (directory / "process.log").open("wb") as log:
        subprocess.run(
            [args.probe.resolve(), "--config", directory / "project.ini"],
            cwd=directory,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=7200,
        )
    records = [json.loads(line) for line in result.read_bytes().splitlines()]
    assert records[-1] == {"event": "passed", "answers": 150, "iterations": 0}
    assert (
        "".join(str(r["answer"]) for r in records if r["event"] == "answer")
        == answers[-1]["archive"]
    )
    print("Mean4 matches 150 archived decisions")
