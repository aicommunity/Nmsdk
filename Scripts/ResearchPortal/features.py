"""Internal feature census for one build. Never release the raw JSON."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from inventory import RESTRICTED, require, unique

ROOT = Path(__file__).resolve().parents[2]


def describe_components(data, files):
    require(data["schema"] == 1 and data["publishable"] is False, "internal probe output required")
    components = data["classes"]
    require(components and all(c["name"] and c["library"] for c in components), "empty registration")
    unique((c["name"] for c in components), "component name")
    described = 0
    reserved = 0
    for component in components:
        name, library = component["name"], component["library"]
        path = f"ClDesc/{library}/ru-RU/{name}.xml"
        component["description"] = path if path in files else None
        component["review"] = "reserved" if RESTRICTED.search(name) else "pending"
        described += path in files
        reserved += component["review"] == "reserved"
    return {"registered": len(components), "description_files": described,
            "without_description": len(components) - described, "reserved_classes": reserved,
            "libraries": dict(Counter(c["library"] for c in components))}


def list_projects(rows, files):
    items = []
    for row in rows:
        path = row["configuration"]
        require(path and "Configs/" + path in files, f"missing configuration: {path}")
        scope = row["scope"]
        require(scope in {"candidate", "diagnosis", "inference", "manual-review",
                          "templates", "time-learner"}, f"unreviewed scope: {scope}")
        reserved = scope == "time-learner" or bool(RESTRICTED.search(path + " " + row["classes"]))
        items.append({"configuration": path, "scope": scope, "review": "reserved" if reserved else "pending",
                      "classes": row["classes"].split(), "has_readme": row["readme"] == "1"})
    unique((item["configuration"] for item in items), "configuration")
    return items


def cli_options(text):
    options = set()
    for line in text.splitlines():
        if line.lstrip().startswith("-"):
            options.update(re.findall(r"--([a-zA-Z][\w-]*)", re.split(r"\s{2,}", line.strip())[0]))
    require({"config", "start-calc", "exit-after-calc"} <= options, "incomplete --help")
    return sorted(options)


def inspect(probe, runtime, root):
    runtime = runtime.resolve()
    ext = ".exe" if os.name == "nt" else ""
    files = set(subprocess.check_output(
        ["git", "-C", str(root / "Bin"), "ls-files", "-z"]).decode("utf-8").split("\0"))
    with tempfile.TemporaryDirectory() as work:
        env = dict(os.environ, HOME=work, USERPROFILE=work, APPDATA=work, LOCALAPPDATA=work,
                   QT_QPA_PLATFORM="offscreen", PATH=str(runtime) + os.pathsep + os.environ["PATH"])
        def call(*args):
            return subprocess.run(args, cwd=work, env=env, check=True, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, timeout=90, stdin=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        report = Path(work) / "registry.json"
        call(probe.resolve(), report)
        data = json.loads(report.read_bytes())
        counts = describe_components(data, files)
        data["probe_sha256"] = sha256(probe.read_bytes()).hexdigest()
        data["commands"] = {}
        for app in ("NeuroModelerConsole", "NeuroModeler"):
            exe = runtime / (app + ext)
            options = cli_options(call(exe, "--help").decode("utf-8", "replace"))
            data["commands"][app] = {"options": options, "sha256": sha256(exe.read_bytes()).hexdigest()}
            counts[app] = len(options)
        guide = Path(work) / "guide.csv"
        call(sys.executable, "-B", root / "Scripts/StructuralTraining/check_manual.py", "--csv", guide)
        with guide.open(encoding="utf-8-sig", newline="") as stream:
            data["structural_help"] = list(csv.DictReader(stream))
        counts["linked_controls"] = len(data["structural_help"])
    with (root / "Docs/GUI/ExperimentCatalog/Inventory.csv").open(encoding="utf-8-sig", newline="") as f:
        data["projects"] = list_projects(csv.DictReader(f), files)
    counts["projects"] = len(data["projects"])
    counts["reserved_projects"] = sum(row["review"] == "reserved" for row in data["projects"])
    counts["scopes"] = dict(Counter(row["scope"] for row in data["projects"]))
    data["totals"] = counts
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--output", type=Path, help="new internal JSON outside the source tree")
    args = parser.parse_args()
    if args.output and args.output.resolve().is_relative_to(ROOT):
        parser.error("keep the unfiltered registry outside the checkout")
    data = inspect(args.probe, args.runtime, ROOT)
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
    print(json.dumps(data["totals"], sort_keys=True))


if __name__ == "__main__":
    main()
