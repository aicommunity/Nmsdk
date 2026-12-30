"""Cross-check a native scenario and an independent full browser or HTTP session."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import UUID

import iris_measure
import iris_native
import iris_protocol as iris
from iris_protocol import fields, require

SHOTS = ("consent-320.png", "live-320.png", "live-1360.png", "result-320.png", "result-1360.png")


def canonical(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode("ascii")


def validate_record(obj, name):
    """Match the exact C++ JSON serialization, including the completion receipt."""
    data = iris.read_json(name, name.name)
    require(data == obj and name.read_bytes() == canonical(obj), f"Incorrect {name.name}")


def check_session(base):
    """Verify all paths under a retained --full test root, independent of the Qt reader."""
    ref = iris.verify(iris.PROFILE, iris.CATALOG, iris.ARCHIVE, iris.CONTROL)
    reports = [p for p in (base/"iris-browser.json", base/"iris-http.json") if p.is_file()]
    require(len(reports) == 1, "Expected one completed test report")
    report = iris.read_json(reports[0], "full test")
    fields(report, "test", status="passed")
    row = report.get("run")
    fields(row, "run", actor="browser", state="completed", partial=0, profileSha256=iris.PROFILE_SHA)
    key = row["id"]
    require(isinstance(key, str) and key == str(UUID(key)), "Invalid run identifier")
    for field in ("queue", "portal", "dispatcher", "engine"):
        require(isinstance(report.get(field), str) and re.fullmatch("[0-9a-f]{64}", report[field]), field)
    folder = base/"workspace/iris2022"/key
    data = iris_measure.dispatcher(folder, ref)
    fields(row, "run", receiptSha256=data["receiptSha256"], engineSha256=data["engineSha256"])
    require(report["engine"] == row["engineSha256"], "Wrong test engine")
    require(type(report.get("elapsed")) in (float, int) and report["elapsed"] > 0, "Invalid duration")
    require(iris_measure.compare(row["stages"], ref)["recordsSha256"] == data["recordsSha256"], "Wrong results")
    prior = ""
    if reports[0].name == "iris-http.json":
        prior = report["cancelled"]["id"]
        require(prior == str(UUID(prior)) and prior != key, "Invalid previous request")
        fields(report["cancelled"], "cancel", state="cancelled", stages=[], receiptSha256=None, partial=0)
        require(data["inputs"] == report["source"], "Unexpected source files")
        channel = "http"
    else:
        channel = report.get("browser")
        require(channel in ("chromium", "firefox"), "Missing browser")
        fields(report, "browser", id=key)
        require(set(report["screenshots"]) == set(SHOTS), "Missing screenshots")
        for name in SHOTS:
            require(iris.digest((base/name).read_bytes()) == report["screenshots"][name], name)
        data["screenshots"] = report["screenshots"]
    owners = {p.parent.name for p in folder.parent.glob("*/request.json")}
    require(owners == ({key, prior} if prior else {key}), "Unexpected additional submission")
    command = dict(action="irisStart", after=prior, command=key, queue=report["queue"])
    if not prior:
        require(report["messages"] == [command, command], "Retry did not match the initial command")
    created = iris.read_json(folder/"request.json", "request")["createdMs"]
    require(isinstance(created, str) and re.fullmatch("[1-9][0-9]{0,18}", created), "Invalid creation time")
    request = dict(command=command, createdMs=created, actor="browser", engineSha256=data["engineSha256"],
                   inputs=data["inputs"], profileSha256=iris.PROFILE_SHA, seconds=1462, version=1)
    validate_record(request, folder/"request.json")
    validate_record(dict(requestSha256=data["requestSha256"]), folder/"started.json")
    validate_record(dict(requestSha256=data["requestSha256"], id=key), folder.parent/"latest.json")
    validate_record(dict(version=1, files=data["outputs"], id=key, partial=0, stages=row["stages"],
                         state="completed", requestSha256=data["requestSha256"]), folder/"receipt.json")
    data.update(channel=channel, after=prior, queue=report["queue"], createdMs=created,
                portal=report["portal"], dispatcher=report["dispatcher"], elapsed=report["elapsed"],
                reportSha256=iris.digest(reports[0].read_bytes()))
    return data


def compare(scenario, session):
    native = iris_native.scenario(scenario)
    remote = check_session(session)
    gui = native["gui"]
    require(gui["runId"] != remote["runId"], "Expected distinct runs")
    for key in ("recordsSha256", "decisions", "structures", "publishedErrors", "first61", "lost51", "equalTotals"):
        require(gui[key] == remote[key], f"{key}: GUI and control series differ")
    return dict(status="passed", native=native, independent=remote)


def run(args):
    """Keep one unique directory per invocation, even after a failure."""
    for field in ("project", "portal", "dispatcher", "console", "driver"):
        path = getattr(args, field).resolve(strict=True)
        require(path.is_dir() if field == "project" else path.is_file(), f"Invalid {field}")
    # Diagnose an unavailable browser before starting a lengthy GUI run.
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch(headless=True)
        browser.close()
    base = args.out.resolve()
    require(not any(p.resolve() == base or p.resolve() in base.parents for p in (iris.PROFILE, args.project)),
            "Specify a separate output directory")
    base.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=base, prefix="iris-"))
    print("Iris2022 evidence", root, flush=True)
    scenario, session = root/"native", root/"control"
    iris_native.run(args.driver.resolve(strict=True), scenario)
    cmd = [sys.executable, "-B", str(Path(__file__).with_name("browser_iris_run.py")),
           "--browser", args.browser, "--out", str(session), "--full"]
    for field in ("project", "portal", "dispatcher", "console"):
        cmd += ["--"+field, str(getattr(args, field).resolve(strict=True))]
    subprocess.run(cmd, check=True)
    report = compare(scenario/"gui/scenario", session)
    with (root/"result.json").open("x", encoding="utf-8") as file:
        print(json.dumps(report, indent=2), file=file)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    check = commands.add_parser("check", help="Read saved observations without running a model")
    check.add_argument("--scenario", type=Path, required=True)
    check.add_argument("--session", type=Path, required=True)
    launch = commands.add_parser("run", help="Start two long calculations and keep the evidence")
    for field in ("project", "portal", "dispatcher", "console", "driver", "out"):
        launch.add_argument("--"+field, type=Path, required=True)
    launch.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    args = parser.parse_args()
    result = run(args) if args.action == "run" else compare(args.scenario, args.session)
    print(json.dumps(result, indent=2))
