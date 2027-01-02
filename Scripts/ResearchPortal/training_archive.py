"""Run a real training and retry only its interrupted archive in a private Qt profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from xml.etree import ElementTree

from desktop_integration import DesktopTemp, environment, private_runtime
from dispatch_integration import require, sha


def template(folder):
    files = ("Model_00.xml", "Parameters_00.xml", "README.md", "Interface.xml", "patterns.json", "project.ini")
    docs = {name: (folder / name).read_bytes() for name in files}
    normalized = b"\0".join(v.replace(b"\r\n", b"\n") for v in docs.values())
    require(hashlib.sha256(normalized).hexdigest() ==
            "6743bed0f039721d5cff0cc39be7932d21ffaa594d2362b59e98569966a335c4", "Unexpected Learner project")
    return docs


def run(driver, root, inputs):
    home = root / "gui"
    case, instances = home / "scenario", root / "instances"
    instances.mkdir(mode=0o700)
    (root / "ipc").mkdir(mode=0o700)
    env = environment(home, instances)
    env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_TRAINING_LANGUAGE="ru", NMSDK_LAB_TEST="1",
               SC_MODE="roundtrip", SC_COUNT="3", SC_DIR=str(case), QT_SCALE_FACTOR="1")
    if os.name == "nt":
        env["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"]) / "Fonts")
    require(driver.name.startswith("ScenarioProbe") and b"NMSDK_PORTAL_TEST_HOME" in driver.read_bytes(),
            "Use the scenario driver with an isolated settings profile")
    exe = private_runtime(driver, home)
    demo = case / "StructuralTraining/Learner"
    demo.mkdir(parents=True)
    for name, data in inputs.items():
        (demo / name).write_bytes(data)
    result = subprocess.run([exe, "--select-scenario"], cwd=exe.parent, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=165,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = case / "events.txt"
    lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
    require(result.returncode == 0 and lines[-1:] == ["PASS"],
            f"Scenario failed ({result.returncode}): {lines[-8:]} {result.stdout[-600:]!r}")
    require((home / "ui-test.ini").is_file() and any((home / "user").rglob("*.ini")),
            "Missing private settings")
    archives = list((case / "Users/StructuralTraining").glob("*/Experiments/*/experiment.json"))
    require(len(archives) == 1, "Expected exactly one archive")
    metadata = json.loads(archives[0].read_bytes())
    folder = archives[0].parents[2]
    names = ("History.xml", "training-settings.json", "patterns.json")
    files = {name: sha(folder / name) for name in names}
    for name, digest in files.items():
        actual = [line for line in lines if line.startswith(name + " ")]
        require(actual == [f"{name} {digest}"] * 2, f"Unexpected changes to {name} during archive retry")
    history = ElementTree.parse(folder / "History.xml").getroot()
    require(history.tag == "History" and history.get("Size") == "1", "Duplicate save point")
    protocol = {k: metadata[k] for k in ("effective", "seconds", "complete")}
    require(protocol == dict(effective=20, seconds=15.341, complete=True), "Unexpected saved Iris result")
    require(lines.count("ok same training session") == 10 and "ok cancel close" in lines and
            "ok failed archive remains pending" in lines and "ok archive restored" in lines,
            "Incomplete scenario")
    return dict(status="passed", driver_sha256=sha(driver), document_sha256=files, protocol=protocol,
                qt_checks=sum(line.startswith("ok ") for line in lines), history_entries=1,
                restored_archives=len(archives), switches=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--driver", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    source = template(args.project)
    with DesktopTemp(prefix="nm-a-") as name:
        report = run(args.driver.resolve(strict=True), Path(name).resolve(), source)
    require(source == template(args.project), "Learner template changed")
    print(json.dumps(report, indent=2))
