"""Run a 400 ms Fig5 calculation with the two installed NeuroModeler binaries."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import zlib

SAMPLE = Path("Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5")
INPUTS = ("project.ini", "Interface.xml", "Model_00.xml", "Parameters_00.xml", "README.md")
COLUMNS = {"PGenerator": (8,), "CSNM": (2, 3, 4), "IaF": (5, 6, 7)}
TICKS = 3200


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def reference(root):
    lab = root / "Bin/Configs/NeuronLab"
    meta = json.loads((lab / "References/Fig5.json").read_bytes())
    columns = ["t0", "t1", "CSNM.Output[0]", "CSNM.Output[1]", "CSNM.Output[2]",
               "IaF.Output[0]", "IaF.Output[1]", "IaF.Output[2]", "PGenerator.Output"]
    if (meta["version"], meta["hz"], meta["columns"], meta["rows"]) != (1, 8000, columns, TICKS):
        raise ValueError("unexpected Fig5 metadata")
    projects = json.loads((lab / "catalog.json").read_bytes())["projects"]
    record, = (p for p in projects if p["name"] == "Fig5")
    data = (lab / "References/Fig5.dat").read_bytes()
    raw = zlib.decompress(data[4:])
    digest = hashlib.sha256(raw).hexdigest()
    # The catalog was generated from a Windows checkout. Accept only the two
    # exact text representations and report raw input hashes independently.
    model = (root / SAMPLE / "Model_00.xml").read_bytes()
    model_crlf = model.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if (int.from_bytes(data[:4], "big") != len(raw) or len(raw) != TICKS * 9 * 8
            or record["control_sha256"] != digest or hashlib.sha256(model_crlf).hexdigest() != record["source"]):
        raise ValueError("Fig5 reference or model does not match the catalog")
    return list(struct.iter_unpack("<9d", raw)), digest


def check_signal(name, lines, rows):
    indices = COLUMNS[name]
    values = []
    for line in lines:
        if not line.strip():
            continue
        i = len(values)
        row = tuple(float(v.replace(",", ".")) for v in line.split())
        if i >= TICKS or len(row) != 2 + len(indices) or not all(map(math.isfinite, row)):
            raise ValueError(f"{name} tick {i}: invalid row {row}")
        expected = (i, rows[i][0], *(rows[i][j] for j in indices))
        for col, (actual, want) in enumerate(zip(row, expected)):
            tol = 0 if col == 0 or col == 3 or (col == 2 and name == "PGenerator") else 1e-12
            if not math.isclose(actual, want, rel_tol=0, abs_tol=tol):
                raise ValueError(f"{name} tick {i} field {col}: got {actual}, expected {want}")
        values.append(row)
    if len(values) != TICKS:
        raise ValueError(f"{name}: got {len(values)} ticks, expected {TICKS}")
    return values


def runtime_logs(runtime):
    return {path: path.read_bytes() for path in (runtime / "EventsLog").rglob("*")
            if path.is_file() and not path.is_symlink()}


def check_runtime(runtime, before):
    for path, data in runtime_logs(runtime).items():
        previous = before.get(path, b"")
        # A previous run may have left logs. Examine appended data or replaced files.
        new = data[len(previous):] if data.startswith(previous) else data
        if b"waiting timed out" in new.lower():
            raise ValueError(f"internal timeout in {path}")


def check_project(project, log, rows):
    for path in [log, *(project / "EventsLog").rglob("*")]:
        if path.is_file() and b"waiting timed out" in path.read_bytes().lower():
            raise ValueError(f"internal timeout in {path}")
    traces = {}
    for name in COLUMNS:
        files = list(project.rglob(name + ".Output.txt"))
        if len(files) != 1 or files[0].is_symlink() or not files[0].resolve().is_relative_to(project.resolve()):
            raise ValueError(f"expected a single new {name}.Output.txt in {project}, got {files}")
        with files[0].open(encoding="utf-8-sig") as f:
            traces[name] = check_signal(name, f, rows)
    return traces


def run(root, runtime, out, report):
    rows, report["control_sha256"] = reference(root)
    report["inputs"] = {name: sha(root / SAMPLE / name) for name in INPUTS}
    first = None
    for name, binary in (("console", "NeuroModelerConsole"), ("gui", "NeuroModeler")):
        report["step"] = name
        home = out / name
        project = home / "Fig5"
        project.mkdir(parents=True)
        for file in INPUTS:
            shutil.copyfile(root / SAMPLE / file, project / file)
        temp = home / "temp"
        temp.mkdir(mode=0o700)
        env = dict(os.environ, HOME=str(home), TEMP=str(temp), TMP=str(temp),
                   USERPROFILE=str(home), XDG_RUNTIME_DIR=str(temp), TMPDIR=str(temp),
                   APPDATA=str(home / "app"), LOCALAPPDATA=str(home / "local"),
                   NMSDK_LAB_HOME=str(home / "lab"), QT_QPA_PLATFORM="offscreen")
        for key in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_CONFIG_HOME", "XDG_CACHE_HOME",
                    "NMSDK_LAB_OUTPUT", "NMSDK_LAB_KEYS"):
            env.pop(key, None)
        exe = runtime / (binary + (".exe" if os.name == "nt" else ""))
        argv = [str(exe)]
        if name == "gui":
            argv += ["--scenario", "designer"]
        argv += ["--config", str(project / "project.ini"), "--start-calc", "--calc-time",
                 "0.4", "--exit-after-calc"]
        item = report[name] = dict(executable_sha256=sha(exe), args=argv[1:])
        log = home / "run.log"
        before = runtime_logs(runtime)
        with log.open("xb") as stream:
            result = subprocess.run(argv, cwd=home, env=env, stdin=subprocess.DEVNULL,
                                    stdout=stream, stderr=subprocess.STDOUT, timeout=120,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        item["exit_code"] = result.returncode
        if result.returncode:
            raise RuntimeError(f"{name} returned {result.returncode}, see {log}")
        check_runtime(runtime, before)
        traces = check_project(project, log, rows)
        item["ticks"] = {k: len(v) for k, v in traces.items()}
        if first is not None and traces != first:
            raise ValueError("GUI and console traces differ")
        first = traces
    if report["inputs"] != {name: sha(root / SAMPLE / name) for name in INPUTS}:
        raise ValueError("source changed while running")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parent.parent.parent)
    parser.add_argument("--runtime", type=Path, required=True, help="directory with both binaries")
    parser.add_argument("--out", type=Path, required=True, help="new directory outside the sources")
    args = parser.parse_args()
    root, runtime, out = args.source.resolve(), args.runtime.resolve(), args.out.resolve()
    if out.is_relative_to(root) or out.is_relative_to(runtime):
        parser.error("--out must be outside the source and runtime directories")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = dict(platform=platform.platform(), status="failed", step="reference")
    try:
        run(root, runtime, out, report)
        report.update(status="passed", step="complete")
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, KeyError, zlib.error) as error:
        report["error"] = str(error)
        print(error, file=sys.stderr)
        return 1
    finally:
        (out / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Fig5: GUI and console both match the reference, 3200 ticks, 7 outputs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
