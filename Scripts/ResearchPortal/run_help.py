"""Check the real Designer's calculation help in two isolated offscreen sessions."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import tempfile

from desktop_integration import DesktopTemp, fig5, launch
from dispatch_integration import require
from live_designer import step


def check_components(manual, topics, steps, language):
    root = manual / "ru" / "components"
    guide = json.loads((root / "ComponentGuide.json").read_bytes())
    dictionary = json.loads((root / "properties.json").read_bytes())
    cases = json.loads(topics.read_bytes())
    for name in ("menu-edit", "xml-window"):
        require((steps / f"inspector-{name}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                f"Missing {language} inspector capture {name}")
    observed = json.loads((steps / "component-help.json").read_bytes())
    require(len(cases) == len(observed) == 5, "Incomplete component help evidence")
    types = {(row["library"], row["registered"]): row for row in guide["components"]}
    fields = {(row["library"], row["registered"], item["property"]): item
              for row in dictionary["components"] for item in row["properties"]}
    require(len(types) == 325 and len(fields) == 9680, "Reference coverage changed")
    for index, (case, text) in enumerate(zip(cases, observed), 1):
        require((steps / f"component-{index:02}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                f"Missing {language} capture {index}")
        pair = (case["library"], case["registered"])
        component = types[pair]
        prop = fields[pair + (case["property"],)]
        family = guide["families"][component["family"]]
        require(case["unit"] == prop["unit"], f"Unit changed for {pair}")
        expected = [*pair, case["property"], component["purpose"], component.get("limit", ""),
                    prop["meaning"], prop["limits"], family["limit"]]
        require(all(" ".join(item.split()) in " ".join(text.split()) for item in expected if item),
                f"Wrong {language} reference for {pair}, property {case['property']}")
        marker = "Unit" if language == "en" else "Единица измерения"
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if case["unit"]:
            require(marker in lines and lines[lines.index(marker)+1:lines.index(marker)+2] == [case["unit"]],
                    f"Wrong {language} displayed unit for {pair}")
        else:
            require(marker not in lines, f"Unsupported unit for {pair}")


def exercise(gui, project, manual, topics, output, language, design_actions=False, window_actions=False, component_actions=False):
    output.mkdir()
    with DesktopTemp(prefix="nm-f1-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        instances.mkdir(mode=0o700)
        (base / "ipc").mkdir(mode=0o700)
        home = base / "desktop-01"
        results = home / "ApplicationRuns"
        known = {}
        identity = launch(stack, gui, instances, fig5(project), known, live=True,
                          application_runs=results, language=language, recent_project=window_actions)
        steps = home / "steps"
        shutil.copytree(manual, steps / "Help")
        shutil.copyfile(topics, steps / "topics.json")
        scenario = "window-help" if window_actions else "design-help" if design_actions else "run-help"
        if component_actions:
            scenario = "component-help"
        (steps / (scenario+".flag")).touch(exist_ok=False)
        try:
            step(steps, known[identity][0], "01-input", scenario+".done")
            require((steps / "live.txt").read_text(encoding="utf-8").splitlines()[-1:] == ["OK PASS"],
                    "Missing F1 verdict")
            receipts = list(results.glob("*/receipt.json"))
            if component_actions:
                require(not receipts and not any(results.iterdir()), "Help triggered a calculation")
                check_components(manual, topics, steps, language)
                print(f"{language} OK, Russian component reference, 5 cases, no model changes")
                return
            if window_actions:
                require(not receipts and not any(results.iterdir()), "Help triggered a calculation")
                for name in ("factory", "strip", "floating"):
                    require((steps / f"{name}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                            f"Missing {language} capture {name}")
                print(f"{language} OK, 32 visits to 26 placement and window commands")
                return
            if design_actions:
                require(not receipts and not any(results.iterdir()), "Help triggered a calculation")
                for name in ("actionCloneCh", "actionRunNSteps"):
                    require((steps / f"{name}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                            f"Missing {language} capture {name}")
                print(f"{language} OK, 38 menu actions and 7 toolbar buttons, no commands triggered")
                return
            require(len(receipts) == 1, "F1 made an extra run or lost the cancellation")
            receipt = json.loads(receipts[0].read_bytes())
            channel, = receipt["result"]["channels"]
            require(receipt["result"]["outcome"] == "cancelled" and channel["completedTicks"] == "0"
                    and receipt["changeCount"] == "0" and not receipt["changes"]
                    and (receipts[0].parent / "output" / "trace.bin").stat().st_size == 0,
                    "Unexpected step or amplitude change during help")
            for name in ("menu-application", "menu-queue", "queue-control", "confirm-start",
                         "schedule", "confirm-cancel", "result"):
                require((steps / f"{name}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"),
                        f"Missing {language} capture {name}")
        finally:
            for path in (steps / "live.txt", steps / "component-help.json", *steps.glob("*.png")):
                if path.is_file():
                    shutil.copyfile(path, output / path.name)
        print(f"{language} OK, 66 topics, 7 screenshots, cancelled at zero ticks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--design-actions", action="store_true")
    modes.add_argument("--window-actions", action="store_true")
    modes.add_argument("--component-actions", action="store_true")
    for argument in ("gui", "project", "manual", "topics"):
        parser.add_argument("--" + argument, required=True, type=Path)
    args = parser.parse_args()
    with ExitStack() as stack:
        output = args.out
        if output:
            output.mkdir(parents=True, exist_ok=False)
        else:
            output = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="nm-guides-")))
        for language in ("ru", "en"):
            exercise(args.gui.resolve(strict=True), args.project.resolve(strict=True),
                     args.manual.resolve(strict=True), args.topics.resolve(strict=True), output / language, language, args.design_actions, args.window_actions, args.component_actions)


if __name__ == "__main__":
    main()
