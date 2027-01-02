"""Six real historical Iris stages, explicit local HTTP import, no completion claim for stages 7..14."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import json
import os
import shutil
import subprocess
import time
import uuid

from playwright.sync_api import sync_playwright, expect
import iris_protocol as iris
from desktop_integration import environment, private_runtime
from dispatch_integration import Session, read, require, sha, stop, until

STORAGE = "NeuroModeler.course.v1"


def verify_stages(path, catalog):
    card, = [v for v in catalog["projects"] if v["name"] == "Iris2022"]
    received = read(path)
    require(len(received) == 6 and card["compatibility"] == 2, "Wrong experiment")
    first, = (path.parent / "Users").rglob("output_data1.txt")
    require(not (first.parent / "output_data7.txt").exists(), "Calculation went past stage six")
    for i, stage in enumerate(received):
        # Reconstruct the observed series from the program's own files before
        # comparing the table with the published reference.
        output = first.with_name(f"output_data{i+1}.txt")
        lines = output.read_bytes().strip().splitlines()
        require(len(lines) == 153 and all(v in (b"0", b"1") for v in lines[3:]), "Raw answer format")
        dimensions = list(map(int, lines[1].split()))
        require(len(dimensions) == 10 and all(n > 0 for n in dimensions), "Raw structure format")
        actual = list(map(int, lines[3:]))
        fp, fn = sum(actual[:50] + actual[100:]), 50 - sum(actual[50:100])
        require(stage == {"epoch": i + 1, "D": dimensions[:5], "S": dimensions[5:],
                          "bits": actual, "fp": fp, "fn": fn, "errors": fp + fn,
                          "51": actual[50], "61": actual[60]}, f"Raw stage {i+1} and GUI differ")
        archived = card["recorded"][i]
        bits = [int(c) for c in archived["bits"]]
        errors = sum(int(50 <= j < 100) != value for j, value in enumerate(bits))
        require(stage["epoch"] == i + 1 and len(bits) == 150 and stage["bits"] == bits
                and stage["D"] == archived["D"] and stage["S"] == archived["S"]
                and stage["51"] == bits[50] and stage["61"] == bits[60]
                and stage["errors"] == errors == iris.PUBLISHED[i], f"Stage {i+1} mismatch")
    changed = [j+1 for j, (a, b) in enumerate(zip(received[3]["bits"], received[4]["bits"])) if a != b]
    require(changed == [54, 57, 73, 78, 94, 134] and received[3]["errors"] == received[4]["errors"] == 12,
            "The example of equal aggregate errors has changed")
    return received[-1]


def browser_import(stack, args, session, proc, expected):
    tool = stack.enter_context(sync_playwright())
    browser = getattr(tool, args.browser).launch(headless=True)
    stack.callback(browser.close)
    page = browser.new_page(viewport={"width": 980, "height": 800})
    page.set_default_timeout(10000)
    received, errors = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def matches(response):
        return (response.url == session.url + "api/lab" and response.request.method == "POST"
                and response.request.post_data_json.get("action") == "trainingEvidence")

    # Count events synchronously. Reading a body in the callback can yield to
    # the UI while the matching response has not yet been counted.
    responses = []
    page.on("response", lambda response: responses.append(response) if matches(response) else None)

    def request(button):
        with page.expect_response(matches) as event:
            button.click()
        response = event.value
        command = response.request.post_data_json
        require(response.status == 200 and set(command) == {"id", "pid", "nonce", "action"}
                and command["pid"] == str(proc.pid), "Unexpected destination")
        require(response.json() == dict(id=command["id"], pid=command["pid"], nonce=command["nonce"],
                                        operation="trainingEvidence", ok=True, version=1, evidence=expected),
                "Browser received different records")
        received.append(command["nonce"])

    page.goto(session.url + "#control")
    button = page.locator('button[data-action="practice"][data-source="structural-training"]')
    expect(button).to_be_enabled()
    diary = lambda: page.evaluate("k => JSON.parse(localStorage.getItem(k))", STORAGE)
    require(diary() is None and not responses, "A background activity read the record")
    request(button)
    expect(page.locator('#nativeEvidenceRows li[data-topic="05"]')).to_have_count(1)
    require(diary() is None, "Preview wrote a record")
    require(len(responses) == 1, f"Preview received {len(responses)} responses")
    page.locator("#nativePractice").screenshot(path=args.out / "preview.png")
    request(page.locator("#nativeImport"))
    expect(page.locator("#nativePracticeNote")).to_contain_text("добавлено записей")
    require(len(responses) == len(received) == len(set(received)) == 2 and
            diary() == dict(version=1, drafts={}, attempts={}, evidence=expected), "Wrong diary entry")
    page.goto(session.url + "#course/05")
    expect(page.locator('#coursePractice [data-skill=desktop][data-status=verified]')).to_be_visible()
    expect(page.locator('#coursePractice [data-skill=browser][data-status=verified]')).to_have_count(0)
    page.locator("#coursePractice").screenshot(path=args.out / "practice.png")
    require(len(responses) == 2, "Unexpected read after import")
    require(not errors, f"Browser errors {errors}")
    return {"browser": args.browser, "version": browser.version, "requests": len(received), "writes": 1}


def exercise(args):
    iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    root = args.out
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    driver = args.driver.read_bytes()
    require(args.driver.name.startswith("ScenarioProbe") and b"course-iris" in driver and
            b"NMSDK_COURSE_GATE" in driver and b"NMSDK_PORTAL_TEST_HOME" in driver, "Wrong Qt driver")
    original = {"catalog.json": iris.CATALOG.read_bytes(),
                **{"Profiles/Iris2022/" + name: (iris.PROFILE / name).read_bytes() for name in iris.FILES}}
    instances = root / "instances"
    home = root / "gui"
    case = home / "scenario"
    for folder in (instances, root / "ipc", case / "StructuralTraining/Catalog/Profiles/Iris2022"):
        folder.mkdir(parents=True, mode=0o700)
    for name, body in original.items():
        (case / "StructuralTraining/Catalog" / name).write_bytes(body)
    env = environment(home, instances)
    env.update(NMSDK_PORTAL_TEST_HOME=str(home), NMSDK_TRAINING_LANGUAGE="ru", NMSDK_LAB_TEST="1",
               SC_MODE="studies", SC_COUNT="3", SC_DIR=str(case), QT_SCALE_FACTOR="1",
               STUDY_ID="-Course" + uuid.uuid4().hex, STUDY_JOB="course-iris", STUDY_KEY="Iris2022",
               STUDY_WIDTH="1600", STUDY_HEIGHT="1000", NMSDK_COURSE_GATE="1")
    if os.name == "nt":
        env["QT_QPA_FONTDIR"] = str(Path(os.environ["SystemRoot"]) / "Fonts")
    runtime = private_runtime(args.gui, home).parent
    exe = runtime / args.driver.name
    shutil.copy(args.driver, exe)
    require(sha(args.driver) == sha(exe), "Driver changed in private runtime")
    start = time.monotonic()
    with ExitStack() as stack:
        with (root / "driver.log").open("xb") as log:
            proc = subprocess.Popen([exe, "--scenario", "structural-training"], cwd=runtime, env=env,
                                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        stack.callback(stop, proc)

        def ready():
            require(proc.poll() is None, f"Unexpected GUI exit {proc.returncode}. See {case/'events.txt'}")
            return (case / "practice.json").is_file()
        until(ready, 21600)
        expected = read(case / "practice.json")
        require(len(expected) == 1 and expected[0]["topic"] == "05" and expected[0]["action"] == "iris-stage" and
                expected[0]["skill"] == "desktop" and expected[0]["interface"] == "window", "Wrong practice")
        last = verify_stages(case / "observed.json", json.loads(original["catalog.json"]))
        session = Session(root, args.portal, args.dispatcher, args.console, args.project)
        session.env = environment(root, instances)
        stack.callback(session.close)
        session.start_manager()
        session.start_web()
        report = browser_import(stack, args, session, proc, expected)
        (case / "verified").touch(exist_ok=False)
        require(proc.wait(timeout=45) == 0, "Qt did not close normally")
        lines = (case / "events.txt").read_text(encoding="utf-8").splitlines()
        require(lines.count("PASS") == 1 and
                [x for x in lines if x.startswith("published ")] == [f"published stage{i}" for i in range(1,7)]
                and not any(x.startswith(("FAIL", "CLIP", "message ")) for x in lines), "Qt checks failed")
        for name, body in original.items():
            require((case / "StructuralTraining/Catalog" / name).read_bytes() == body, f"Profile changed {name}")
    report.update(model="Iris2022", stages=6, answers=900, complete=False, elapsed=time.monotonic()-start,
                  qtChecks=sum(x.startswith("ok ") for x in lines), driverSha256=sha(exe),
                  last={k: last[k] for k in ("epoch", "D", "S", "51", "61", "errors")})
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("driver", "gui", "console", "portal", "dispatcher", "project"):
        parser.add_argument("--" + name, type=lambda s: Path(s).resolve(strict=True), required=True)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--out", type=Path)
    destination.add_argument("--evidence-dir", type=Path)
    args = parser.parse_args()
    if args.evidence_dir:
        args.out = args.evidence_dir / f"practice-{args.browser}-{uuid.uuid4().hex}"
    args.out = args.out.resolve()
    text = json.dumps(exercise(args), ensure_ascii=False, indent=2)
    (args.out / "native-training.json").write_text(text + "\n", encoding="utf-8")
    print(text)
