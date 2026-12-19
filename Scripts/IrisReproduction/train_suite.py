"""Run from Nmsdk root. No changes to the production solver or the source configurations."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
os.environ.setdefault("IRIS_WORK", "build/iris-train-repeat")
from check import work
from train_evidence import cases


def launch(script, *args):
    subprocess.run([sys.executable, "-u", here / script, *args], check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "jobs",
        nargs="*",
        help="Experiment identifiers from train_evidence.cases. Default: order, modern.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Include both full native runs, all controls and summary.",
    )
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Assemble logs from an existing IRIS_WORK directory.",
    )
    args = parser.parse_args()
    jobs = list(cases) if args.all else (args.jobs or ["order", "modern"])
    if any(name not in cases for name in jobs) or (args.all and args.jobs):
        parser.error("Choose --all or experiment IDs: " + ", ".join(cases))
    if not args.verify_only:
        if not (work / "tools/training/NeuroModelerConsole.exe").is_file():
            launch("training_build.py")
        for name in jobs:
            seed, order, rounded, period, tests = cases[name]
            flags = {
                (1, 1): [],
                (0, 0): ["--modern"],
                (1, 0): ["--old-seed-only"],
                (0, 1): ["--modern-seed"],
            }[seed, order].copy()
            if rounded:
                flags.append("--rounded")
            if tests:
                flags.extend(["--tests", str(tests)])
            else:
                flags.extend(["--cold", "61"])
            launch("train_chain.py", name, "--period", str(period), *flags)
    launch("train_evidence.py", *jobs)


if __name__ == "__main__":
    main()
