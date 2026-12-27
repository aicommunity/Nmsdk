"""Windows GUI batch mode: verify the exit code when autosave cannot publish project.ini.

Run with a Release runtime directory and a fresh output directory. Set QT_ROOT
to a matching Qt build with the offscreen platform plugin for unattended runs.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def snapshot(project):
    return {file.name: hashlib.sha256(file.read_bytes()).hexdigest()
            for file in project.iterdir() if file.is_file()}


def check(runtime, out):
    if sys.platform != "win32":
        raise SystemExit("This test relies on Windows file sharing semantics.")
    source = Path(__file__).resolve().parents[2] / "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
    exe = "NeuroModeler.exe"
    out.mkdir(parents=True, exist_ok=False)
    work = out / "Bin/Platform/Win"
    work.mkdir(parents=True)
    for name in (exe, "NeuroModeler.ini", "qt.conf"):
        if (runtime / name).is_file():
            shutil.copyfile(runtime / name, work / name)
    for name in ("Styles", "WatchTemplates", "WatchPresets"):
        if (runtime / name).is_dir():
            shutil.copytree(runtime / name, work / name)
    env = dict(os.environ, PATH=os.pathsep.join((str(runtime), os.environ["PATH"])))
    if "QT_ROOT" in env:
        env.update(QT_QPA_PLATFORM="offscreen", QT_PLUGIN_PATH=str(Path(env["QT_ROOT"]) / "plugins"),
                   QT_QPA_FONTDIR=str(Path(env["WINDIR"]) / "Fonts"))
    for name in ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "NMSDK_LAB_HOME", "NMSDK_TRAINING_USER_DIR", "TEMP", "TMP"):
        folder = out / name
        folder.mkdir()
        env[name] = str(folder)
    rows = []
    for case, autosave, locked in (("locked-off", False, True), ("locked-on", True, True),
                                    ("retry", True, False)):
        project = out / "Bin/Configs" / ("auto" if autosave else "manual")
        ini = project / "project.ini"
        if case != "retry":
            shutil.copytree(source, project)
            if autosave:
                old = b"<ProjectAutoSaveFlag>0</ProjectAutoSaveFlag>"
                data = ini.read_bytes()
                assert data.count(old) == 1
                ini.write_bytes(data.replace(old, old.replace(b">0<", b">1<")))
        before = snapshot(project)
        stamp = ini.stat().st_mtime_ns
        # The Windows CRT permits a second reader but denies file replacement.
        hold = ini.open("rb") if locked else None
        try:
            with (out / (case + ".log")).open("wb") as stream:
                result = subprocess.run([work / exe, "--scenario", "designer", "--config", ini,
                                         "--start-calc", "--calc-time", "0.4", "--exit-after-calc"],
                                        cwd=work, env=env, stdout=stream, stderr=stream, timeout=120)
        finally:
            if hold:
                hold.close()
        row = dict(case=case, code=result.returncode, unchanged=snapshot(project) == before,
                   replaced=ini.stat().st_mtime_ns != stamp, pending=bool(list(project.glob(".rdk-save*"))))
        print(row, flush=True)
        rows.append(row)
    (out / "results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    off, fail, retry = rows
    assert off["code"] == retry["code"] == 0 and retry["replaced"], rows
    assert not any(row["pending"] for row in rows), rows
    assert all(row["unchanged"] and not row["replaced"] for row in (off, fail)), rows
    assert fail["code"] == 1, rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    check(args.runtime.resolve(), args.out.resolve())
