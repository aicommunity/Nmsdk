"""Run the 14-stage Iris2022 GUI pilot in a new private workspace and retain the evidence."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

from desktop_integration import environment, private_runtime
import iris_measure
import iris_protocol as iris
import iris_traces


def events(lines):
    """Qt 6 may ask to discard the private copy after the final PASS."""
    iris.require(lines.count("PASS") == 1 and
                 lines[lines.index("PASS")+1:] in ([], ["ok discard in test copy"]), "GUI did not finish cleanly")
    iris.require(not any(line.startswith(("FAIL", "CLIP", "message ")) for line in lines), "GUI or layout failure")
    expected = ["primary", "first-answer"] + [f"stage{i:02}" for i in range(1, 15)]
    iris.require([s for s in lines if s.startswith("published ")] == ["published "+s for s in expected],
                 "Missing or misordered GUI checkpoints")
    iris.require(lines.count("ok archived responses") == 3, "Missing saved responses")
    return dict(checks=sum(s.startswith("ok ") for s in lines), discardAfterPass=lines[-1] != "PASS")


def scenario(folder):
    ref = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    log = (folder/"events.txt").read_text(encoding="utf-8").splitlines()
    info = events(log)
    gui = iris_measure.gui(folder, ref)
    signals = iris_traces.verify(folder)
    iris.require(gui["runId"] == signals["runId"], "Mixed GUI experiments")
    return dict(status="passed", gui=gui, signals=signals, **info)


def run(driver, root):
    iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    iris.require(driver.name.startswith("ScenarioProbe") and b"eremenko-portal" in driver.read_bytes(),
                 "Build the current ScenarioProbe with --scenarios")
    source = {"catalog.json": iris.CATALOG, **{"Profiles/Iris2022/"+k: iris.PROFILE/k for k in iris.FILES}}
    original = {name: path.read_bytes() for name, path in source.items()}
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    home, instances = root/"gui", root/"instances"
    instances.mkdir(mode=0o700)
    (root/"ipc").mkdir(mode=0o700)
    case = home/"scenario"
    env = environment(home, instances)
    env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_TRAINING_LANGUAGE="ru", NMSDK_LAB_TEST="1",
               SC_MODE="studies", SC_COUNT="3", SC_DIR=str(case), QT_SCALE_FACTOR="1",
               STUDY_ID="-Iris"+uuid.uuid4().hex, STUDY_JOB="eremenko-portal", STUDY_KEY="Iris2022",
               STUDY_WIDTH="1600", STUDY_HEIGHT="1000")
    if os.name == "nt":
        env["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"])/"Fonts")
    exe = private_runtime(driver, home)
    digest = iris.digest(exe.read_bytes())
    catalog = case/"StructuralTraining/Catalog"
    (catalog/"Profiles/Iris2022").mkdir(parents=True)
    for name, data in original.items():
        (catalog/name).write_bytes(data)
    start = time.monotonic()
    with (root/"driver.log").open("xb") as log:
        proc = subprocess.run([exe, "--scenario", "structural-training"], cwd=exe.parent, env=env,
                              stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=21600,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    elapsed = time.monotonic()-start
    iris.require(proc.returncode == 0, f"GUI exit {proc.returncode}, see {root/'driver.log'}")
    iris.require((home/"ui-test.ini").is_file(), "Missing private Qt settings")
    iris.require(digest == iris.digest(exe.read_bytes()), "GUI binary changed")
    for name, data in original.items():
        iris.require(source[name].read_bytes() == data == (catalog/name).read_bytes(), f"Input changed: {name}")
    result = scenario(case)
    result.update(exitCode=0, elapsed=elapsed, driver=digest, offscreen=True,
                  source={k: iris.digest(v) for k, v in original.items()})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--driver", type=Path, help="Start a complete GUI pilot in a new --out directory")
    source.add_argument("--scenario", type=Path, help="Read existing checkpoints, archives and event log")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.driver:
        if not args.out:
            parser.error("--driver requires --out")
        report = run(args.driver.resolve(strict=True), args.out.resolve())
        with (args.out/"iris-gui.json").open("x", encoding="utf-8") as file:
            print(json.dumps(report, indent=2), file=file)
    else:
        if args.out:
            parser.error("--out is only for a new run")
        report = scenario(args.scenario)
    print(json.dumps(report, indent=2))
