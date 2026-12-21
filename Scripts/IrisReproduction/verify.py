"""Verify the bundled reference vectors or replay selected cases with the installed console."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from check import base, runtimes, sha, stages
from install import root
from inverse import mean
from transfer import answers, author, bits, compare, reconstruction, response, truth


def trials():
    yield "iris-mean", base / "iris-mean", answers[-1]["answers"]
    yield "Mean4", root / "Mean4", answers[-1]["archive"]
    yield "Mean2022", root / "Mean2022", mean()["bits"]
    for i, stage in enumerate(author(), 1):
        for family in ("Lag", "Stage"):
            name = f"{family}{i:02}"
            path = root / name
            calc = response(
                stage["D"], stage["S"], 0, np.loadtxt(path / "input_data.txt")
            )
            prediction = bits(calc.max(axis=1) > 0.0115)
            if family == "Lag":
                assert prediction == stage["bits"], name
            yield name, path, prediction


def replay(name, path, expected, runtime):
    exe = runtime / (
        "NeuroModelerConsole.exe" if os.name == "nt" else "NeuroModelerConsole"
    )
    with tempfile.TemporaryDirectory(prefix="iris-") as tmp:
        folder = Path(tmp) / name
        shutil.copytree(
            path,
            folder,
            ignore=shutil.ignore_patterns("output_data*", "History.xml", "EventsLog"),
        )
        command = [
            exe,
            "--config",
            folder / "project.ini",
            "--start-calc",
            "--calc-time",
            "101",
            "--exit-after-calc",
        ]
        with (folder / "console.log").open("wb") as log:
            subprocess.run(
                command,
                cwd=runtime,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
                timeout=7200,
            )
        data = stages(folder)
        assert len(data) == 1 and len(data[0]["bits"]) == 150, (name, data)
        diff = [
            j + 1 for j, (a, b) in enumerate(zip(expected, data[0]["bits"])) if a != b
        ]
        assert not diff, (name, diff)
        print(name, sha(exe), data[0], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runtime", type=Path, default=runtimes["head"])
    ap.add_argument(
        "--console", nargs="+", help="iris-mean Mean4 Mean2022 Lag06 or all"
    )
    args = ap.parse_args()
    checks = compare()
    assert len(checks) == 44 and not any(
        r["mismatch"] for r in checks if r["version"] != "paper"
    )
    assert all(r["flips"] == 0 for r in reconstruction() if r["test"] == "historical")
    cases = list(trials())
    assert len(cases) == 31
    registry = json.loads((root.parent / "catalog.json").read_bytes())["projects"]
    for name, path, expected in cases:
        row = next(
            card for card in registry if (base.parent / card["path"]).parent == path
        )
        for f, digest in row["files"].items():
            from hashlib import sha256

            assert (
                sha256((path / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                == digest
            ), (name, f)
        if name.startswith("Lag") or name == "Mean2022":
            raw = (path / "input_data.txt").read_bytes()
            assert len(raw.splitlines()) == 150 and raw.rstrip() == raw
            dataset = json.loads((path / "patterns.json").read_bytes())["dataset"]
            assert (
                dataset[0]["id"] == row["target"]
                and len({p["id"] for p in dataset}) == 151
            )
            assert np.array_equal(
                np.loadtxt(path / "input_data.txt"),
                np.array([p["pattern"] for p in dataset if p["split"] == 2]),
            )
        if name.startswith("Lag") or name == "Mean4":
            assert row["recorded"][0]["bits"] == expected
        if name == "Mean2022":
            assert not row.get("recorded") and expected == bits(
                response(
                    mean()["D"], mean()["S"], 0, np.loadtxt(path / "input_data.txt")
                ).max(axis=1)
                > 0.0115
            )
        if name in ("iris-mean", "Mean4", "Mean2022"):
            total = sum(int(b) != v for b, v in zip(expected, truth))
            assert total == {"iris-mean": 26, "Mean4": 9, "Mean2022": 20}[name], (
                name,
                total,
            )
    print(
        "31 cases, 2 x 2250 previous decisions and 2100 reconstructed author decisions verified."
    )
    if args.console:
        assert set(args.console) <= {name for name, _, _ in cases} | {"all"}
        for name, path, expected in cases:
            if name in args.console or "all" in args.console:
                replay(name, path, expected, args.runtime.resolve())
