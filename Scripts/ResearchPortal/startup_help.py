"""Verify installed Qt option lists and replay the documented desktop example on clean Fig5 copies."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from desktop_integration import DesktopTemp, environment, fig5, private_runtime
from dispatch_integration import require
from smoke import SAMPLE, check_project, check_runtime, reference, runtime_logs, sha
from test_gui_start import KEYS
from test_service_start import PUBLIC

ROOT = Path(__file__).resolve().parents[2]


def invoke(exe, env, args, expected=0, limit=15):
    run = subprocess.run([exe, *args], env=env, cwd=exe.parent, stdin=subprocess.DEVNULL,
                         capture_output=True, timeout=limit, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    require(run.returncode == expected, f"{exe.name} {args[0]} returned {run.returncode}, expected {expected}")
    return run


def options(exe, env, expected, page=None, service=None):
    keys = set(expected)
    if os.name != "nt":
        keys.remove("-?")
    aliases = ["--help", "-h"] + (["-?"] if os.name == "nt" else [])
    for arg in [*aliases, "--help-all"]:
        raw = invoke(exe, env, [arg]).stdout
        text = raw.decode("utf-8", "replace")
        found = set(re.findall(r"(?:^|[ \t,])(--[a-zA-Z0-9-]+|-[a-zA-Z?])(?=[ \t,\r\n]|$)", text, re.M))
        require(keys <= found if arg == "--help-all" else keys == found,
                f"{exe.name} {arg} option mismatch: {sorted(keys ^ found)}")
        if service:
            require("#help/service-start/"+service in text, "Missing guide address for "+service)
        if page:
            require(page.as_uri() in text and page.is_file(), f"{exe.name} manual URL")
    return dict(keys=len(keys), queries=len(aliases)+1)


def exercise(args):
    inputs = fig5(ROOT / SAMPLE)
    rows, control = reference(ROOT)
    report = dict(control=control, services={}, desktop={})
    with DesktopTemp(prefix="nm-cli-") as directory:
        root = Path(directory).resolve()
        instances = root / "instances"
        instances.mkdir(mode=0o700)
        (root / "ipc").mkdir(mode=0o700)
        home = root / "Test 01"
        env = environment(home, instances)
        env.update(NMSDK_PORTAL_TEST_HOME=str(home), QT_FORCE_STDERR_LOGGING="1")
        if os.name == "nt":
            env["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"]) / "Fonts")
        for program, names in PUBLIC.items():
            service = getattr(args, program.lower())
            if service:
                keys = {"--"+key for key in names} | {"--help", "--help-all", "-h", "-?"}
                report["services"][program] = dict(exe=sha(service), **options(service.resolve(), env, keys, service=program.lower()))
        gui = private_runtime(args.gui.resolve(), home)
        report["exe"] = sha(gui)
        before = runtime_logs(gui.parent)
        for lang in ("ru", "en"):
            env["NMSDK_TRAINING_LANGUAGE"] = lang
            page = home / "Help" / lang / "gui-start.html"
            page.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / "Bin/Help" / lang / page.name, page)
            checked = options(gui, env, KEYS, page)
            project = home / lang / "Fig5"
            project.mkdir(parents=True)
            for name, data in inputs.items():
                (project / name).write_bytes(data)
            # Fixed arguments only. Never feed untrusted HTML examples to a shell.
            run = invoke(gui, env, ["--scenario", "designer", "--config", str(project / "project.ini"),
                                    "--start-calc", "--calc-time", "0.4", "--exit-after-calc"], limit=90)
            log = home / (lang+".log")
            log.write_bytes(run.stdout + b"\n" + run.stderr)
            actual = check_project(project, log, rows)
            signatures = {name: sha(next(project.rglob(name+".Output.txt"))) for name in actual}
            report["desktop"][lang] = dict(**checked, ticks={k: len(v) for k, v in actual.items()}, files=signatures)
        require(report["desktop"]["ru"] == report["desktop"]["en"], "Language changed the example")
        for conflict in (["--scenario", "designer", "--select-scenario"],
                         ["--scenario", "neuron-lab", "--start-calc"]):
            result = invoke(gui, env, conflict, expected=2, limit=30)
            require(b"conflicting automation options" in result.stderr, "Wrong rejection")
        report["conflicts"] = 2
        check_runtime(gui.parent, before)
    require(inputs == fig5(ROOT / SAMPLE), "Source project changed")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("gui", "portal", "dispatcher", "compute"):
        parser.add_argument("--"+name, type=Path, required=name != "compute")
    print(json.dumps(exercise(parser.parse_args()), indent=2, sort_keys=True))
