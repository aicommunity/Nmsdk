"""Run native F1 in two isolated offscreen training profiles, including an actual paused iteration."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from desktop_integration import DesktopTemp, environment, private_runtime
from dispatch_integration import require, sha
from training_archive import template

SHOTS = ("catalog-help", "toolbar-help", "protocol-help", "dataset-menu", "overlap-help",
         "input-help", "paused-help", "wave-help")
TOPICS = ("training.html#catalog", "training.html#create", "training.html#files",
          "training-protocols.html#compare", "training-protocols.html#compare", "training-protocols.html#single",
          "training-data.html#encoding", "training-controls.html#more", "training-data.html#spikes",
          "training-data.html#spikes", *("training-controls.html#keys",)*4,
          "training-plots.html#signal1", "training-plots.html#scale")


def exercise(driver, source, manual, output, language):
    output.mkdir()
    with DesktopTemp(prefix="nm-training-f1-") as work:
        root = Path(work).resolve()
        home, instances = root / "gui", root / "instances"
        case = home / "scenario"
        for folder in (instances, root/"ipc"):
            folder.mkdir(mode=0o700)
        env = environment(home, instances)
        env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_TRAINING_LANGUAGE=language, NMSDK_LAB_TEST="1",
                   SC_MODE="training-help", SC_COUNT="3", SC_DIR=str(case), QT_SCALE_FACTOR="1")
        if os.name == "nt":
            env["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"]) / "Fonts")
        exe = private_runtime(driver, home)
        demo = case / "StructuralTraining/Learner"
        demo.mkdir(parents=True)
        for name, data in source.items():
            (demo / name).write_bytes(data)
        shutil.copytree(manual, case/"Help")
        log = case/"events.txt"
        try:
            result = subprocess.run([exe, "--select-scenario"], cwd=exe.parent, env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=165,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            lines = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
            require(result.returncode == 0 and lines[-1:] == ["PASS"],
                    f"Scenario failed ({result.returncode}): {lines[-8:]} {result.stdout[-600:]!r}")
            require((home/"ui-test.ini").is_file() and any((home/"user").rglob("*.ini")),
                    "Missing private settings")
            topics = [line.split(" ", 3)[-1] for line in lines if line.startswith(f"ok {language} F1 ")]
            other = "en" if language == "ru" else "ru"
            require(topics == list(TOPICS) and
                    lines.count(f"ok {other} F1 training-protocols.html#compare") == 1, "Missing F1 transitions")
            model_us, = [int(line.split()[1]) for line in lines if line.startswith("MODEL_US ")]
            require(model_us == 667000 and "ok clock, graph and pause preserved" in lines and "ok explicit stop only" in lines and
                    "ok no spike selected by F1" in lines and "ok unchanged inputs and no training" in lines and
                    "ok cancel keeps draft open" in lines and "ok explicit discard of private draft" in lines,
                    "No stable paused training or unexpected side effects")
            copies = case / "Users/StructuralTraining"
            require(template(demo) == source and len(list(copies.glob("*/project.ini"))) == 1 and
                    not any(copies.rglob("experiment.json")), "Changed template, extra project or implicit archive")
            for name in SHOTS:
                require((case/(name+".png")).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                        f"Missing {language} capture {name}")
            report = dict(language=language, model_time_us=model_us, topics=topics, captures=list(SHOTS),
                          pages={name:sha(case/"Help"/language/name) for name in sorted({s.split("#")[0] for s in topics})},
                          driver_sha256=sha(driver))
            (output/"result.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
            print(f"{language} OK, {len(SHOTS)} captures, paused at {model_us} us, explicit stop")
        finally:
            for path in (log, *(case/(name+".png") for name in SHOTS)):
                if path.is_file():
                    shutil.copyfile(path, output/path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("driver", "project", "manual"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    driver = args.driver.resolve(strict=True)
    require(driver.name.startswith("ScenarioProbe") and b"NMSDK_PORTAL_TEST_HOME" in driver.read_bytes() and
            b"training-help" in driver.read_bytes(), "Expected an isolated ScenarioProbe with training-help")
    source = template(args.project)
    with ExitStack() as stack:
        output = args.out
        if output:
            output.mkdir(parents=True, exist_ok=False)
        else:
            output = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="nm-training-help-")))
        for language in ("ru", "en"):
            exercise(driver, source, args.manual.resolve(strict=True), output/language, language)
            require(source == template(args.project), "Learner template changed")


if __name__ == "__main__":
    main()
