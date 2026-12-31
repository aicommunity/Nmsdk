"""Exercise native F1 in a private Fig5 laboratory in Russian and English."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import tempfile
import zlib

from desktop_integration import DesktopTemp, fig5
from dispatch_integration import read, require, sha
from lab_session import checkpoint, start_lab

SHOTS = ("series", "diagram-menu", "lanes-menu", "channel", "resume", "until-menu", "pause")


def exercise(args, output, language):
    output.mkdir()
    with DesktopTemp(prefix="nm-lab-f1-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        for folder in (instances, base / "ipc"):
            folder.mkdir(mode=0o700)
        files = fig5(args.project)
        known = {}
        key, steps, project = start_lab(stack, args, instances, files, known, mode="help", language=language)
        worker = known[key][0]
        try:
            shutil.copytree(args.manual, steps / "Help")
            initial = read(steps / "00-ready.json")
            require(initial["lab"]["label"] == "Fig5" and initial["lab"]["run"] is None and
                    initial["visible"] and initial["ticks"] == 0, "Expected Fig5 before a first run")
            final = checkpoint(steps, worker, "01-checked", "01-help")
            run = final["lab"]["run"]
            count = final["ticks"]
            require(final["parent"] == initial["parent"] == str(worker.pid) and final["visible"] and
                    final["lab"]["project"] == initial["lab"]["project"] and not final["child"] and
                    run["phase"] == "cancelled" and not run["pid"] and run["ticks"] == count and
                    1 < count < 3200 and run["hz"] == 8000, "Unexpected laboratory run or project")
            (steps / "02-exit").touch(exist_ok=False)
            require(worker.wait(timeout=15) == 0, "Laboratory did not exit normally")
            log = (steps.parent / "tests.log").read_text(encoding="utf-8").splitlines()
            require(log[-1:] == ["DONE help"] and all(line.startswith("OK ") for line in log[:-1]),
                    "Incomplete Qt evidence")
            folder = steps.parent / final["directory"]
            require(list(steps.parent.glob("*/experiment.json")) == [folder / "experiment.json"] and
                    not any(steps.parent.glob("Designer-*")) and not any(steps.parent.glob("Report-*")),
                    "Help issued a command or created additional results")
            document, meta = read(folder / "experiment.json"), read(folder / "trace.json")
            require(document["format"] == "NeuronLab/1" and document["name"] == "Fig5" and
                    document["state"] == ("Прервано" if language == "ru" else "Stopped") and
                    document["duration"] == 400 and document["hz"] == meta["hz"] == 8000 and
                    (folder / "trace.bin").stat().st_size == count * len(meta["columns"]) * 8,
                    "Wrong state, time or sample count in saved recording")
            ref = base / "lab/Configs/NeuronLab/References/Fig5.dat"
            require((folder / "reference.bin").read_bytes() == zlib.decompress(ref.read_bytes()[4:]) and
                    fig5(project) == files == fig5(args.project), "Changed reference or source model")
            for name in SHOTS:
                require((steps / (name+".png")).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                        f"Missing {language} capture {name}")
            topics = [line.partition("#")[2] for line in log if line.startswith("OK "+language+" F1 #")]
            require(topics == ["model", "structure", "stimulus", "series-plan", "series-plan", "diagram",
                               "layout", "channel", "channel", "channel", "export", "run", "run", "until", "run"],
                    "Missing F1 transitions or language switch")
            result = dict(language=language, phase=run["phase"], ticks=count, hz=run["hz"],
                          trace_sha256=sha(folder / "trace.bin"), guide_sha256=sha(args.manual/language/"neuron-lab.html"),
                          topics=topics,
                          captures=list(SHOTS))
            (output / "result.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
            print(f"{language} OK, {len(SHOTS)} captures, one stopped Fig5 run, {count} ticks")
        finally:
            for path in (steps.parent / "tests.log", *steps.glob("*.png")):
                if path.is_file():
                    shutil.copyfile(path, output / path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("gui", "console", "driver", "project", "manual"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    for name in ("gui", "console", "driver", "project", "manual"):
        setattr(args, name, getattr(args, name).resolve(strict=True))
    with ExitStack() as stack:
        output = args.out
        if output:
            output.mkdir(parents=True, exist_ok=False)
        else:
            output = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="nm-lab-help-")))
        for language in ("ru", "en"):
            exercise(args, output/language, language)


if __name__ == "__main__":
    main()
