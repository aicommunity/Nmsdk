"""Exercise RDK path resolution entirely on throw-away copies of the approved Fig5 inputs."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
from xml.sax.saxutils import escape

from desktop_integration import DesktopTemp, environment, fig5
from dispatch_integration import require
from smoke import COLUMNS


def inventory(root, outputs=()):
    return {f.relative_to(root).as_posix(): (hashlib.sha256(f.read_bytes()).hexdigest(),
                                            f.stat().st_mtime_ns, f.stat().st_ino) if f.is_file() else None
            for f in root.rglob("*") if not any(f.is_relative_to(path) for path in outputs)}


def read_signals(project):
    series = {}
    for key, columns in COLUMNS.items():
        path = project / "StatisticLog" / (key + ".Output.txt")
        rows = path.read_text("utf-8-sig").splitlines()
        require(len(rows) == 3200, key + ": incomplete signal")
        for i, line in enumerate(rows):
            tick, time, *levels = map(float, line.replace(",", ".").split())
            require(len(levels) == len(columns) and all(map(math.isfinite, levels)), key + ": channel values")
            require(i == tick and abs(time - i / 8000) <= 1e-12, key + ": time")
            if key == "PGenerator":
                expected = 0.5 if 800 <= i < 808 or 2400 <= i < 2408 else 0
                require(levels == [expected], f"Shared parameter ignored at tick {i}")
        series[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    return series


def exercise(console, files, root, case, calculate=False):
    env = environment(root / "state", root / "instances")
    (root / "ipc").mkdir()
    exe = root / "app" / console.name
    exe.parent.mkdir()
    shutil.copy2(console, exe)
    for name in ("PATH", "LD_LIBRARY_PATH"):
        env[name] = os.pathsep.join(filter(None, (str(console.parent), env.get(name))))
    project = root / "inputs" / "Fig5"
    cwd = root / "work" / "run"
    project.mkdir(parents=True)
    cwd.mkdir(parents=True)
    for name, data in files.items():
        (project / name).write_bytes(data)
    config = project / "project.ini"
    xml = config.read_bytes()
    if calculate:
        # Keep the model at amplitude 1. Only a successful parameter load yields 0.5.
        params = project / "Parameters_00.xml"
        changed, count = re.subn(rb"(<Amplitude\b[^>]*>)1</Amplitude>", rb"\g<1>0.5</Amplitude>", params.read_bytes())
        require(count == 1, "Unsupported parameter fixture")
        params.write_bytes(changed)
    else:
        xml = xml.replace(b"<ProjectAutoSaveFlag>0", b"<ProjectAutoSaveFlag>1")
        require(xml != files["project.ini"], "Unsupported auto-save fixture")
    expected = None
    names = {"Model_00.xml": "model/part.xml", "Parameters_00.xml": "../shared/part.xml",
             "Interface.xml": "ui/part.xml"}
    for old, chosen in names.items():
        if case == "simple":
            break
        target = (cwd if case == "legacy" else project) / chosen
        target.parent.mkdir(parents=True, exist_ok=True)
        reference = target.resolve().as_posix() if case == "absolute" else chosen
        if case == "missing" and old == "Parameters_00.xml":
            expected = chosen
            (project / old).unlink()
        elif case == "non-regular" and old == "Interface.xml":
            expected = "Cannot prepare validation copy"
            target.mkdir()
            (project / old).unlink()
        else:
            (project / old).rename(target)
        if case == "ambiguous" and old == "Parameters_00.xml":
            expected = "Ambiguous project reference"
            other = cwd / chosen
            other.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(target, other)
        require(xml.count(old.encode()) == 1, "Unsupported input field")
        xml = xml.replace(old.encode(), escape(reference).encode())
    if case == "no-temp":
        obstacle = root / "not-a-directory"
        obstacle.write_bytes(b"fixture")
        env.update(TEMP=str(obstacle), TMP=str(obstacle), TMPDIR=str(obstacle))
        expected = "Cannot prepare validation copy"
    if case in ("temp-equal", "temp-inside", "temp-parent"):
        location = {"temp-equal": project, "temp-inside": project / "temporary",
                    "temp-parent": project.parent}[case]
        location.mkdir(exist_ok=True)
        env.update(TEMP=str(location), TMP=str(location), TMPDIR=str(location))
        if case != "temp-parent":
            expected = "Validation workspace must be outside the project directory"
    config.write_bytes(xml)
    saved = [inventory(root / name) for name in ("inputs", "work")]
    arg = str(config) if case == "absolute" else os.path.relpath(config, cwd)
    args = ["--config", arg, "--start-calc", "--calc-time", "0.4", "--exit-after-calc"] if calculate else [
        "--check-config", arg]
    result = subprocess.run([exe, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = (result.stdout + result.stderr).decode("utf-8", "replace")
    outputs = [project / name for name in ("EventsLog", "StatisticLog")] if calculate else []
    require([inventory(root / name, outputs) for name in ("inputs", "work")] == saved, f"{case}: touched input or cwd")
    if calculate:
        require(result.returncode == int(bool(expected)), f"{case}: code {result.returncode} {log[-750:]}")
        if expected:
            require(not (project / "StatisticLog").exists(), "Calculation with an ambiguous path")
            return None
        return read_signals(project)
    require(not list(root.rglob("nmsdk_validate_*")), f"{case}: validation workspace left behind")
    verdict = "Configuration is INVALID" if expected else "Configuration is VALID"
    require(result.returncode == int(bool(expected)) and verdict in log and
            (expected or "Warnings: 0") in log, f"{case}: code {result.returncode} {log[-750:]}")
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--console", required=True, type=Path)
    parser.add_argument("--project", required=True, type=Path)
    args = parser.parse_args()
    files = fig5(args.project)
    cases = {}
    for case in ("simple", "relative", "absolute", "legacy", "ambiguous", "missing", "non-regular", "no-temp",
                 "temp-equal", "temp-inside", "temp-parent"):
        with DesktopTemp(prefix="nm-refs-") as directory:
            cases[case] = exercise(args.console.resolve(strict=True), files, Path(directory).resolve(), case)
    series = {}
    for case in ("simple", "relative", "absolute", "legacy", "ambiguous"):
        with DesktopTemp(prefix="nm-signals-") as directory:
            current = exercise(args.console.resolve(strict=True), files, Path(directory).resolve(), case, True)
            if case == "simple":
                series = current
            else:
                require(current == (None if case == "ambiguous" else series), case + ": signal disagreement")
    require(fig5(args.project) == files, "Original project changed")
    print(json.dumps({"status": "passed", "exitCodes": cases, "series": series}, indent=2))


if __name__ == "__main__":
    main()
