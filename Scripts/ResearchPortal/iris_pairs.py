"""Read the four recognition projects from task 30.05 and compare by object number."""
import argparse
import json
from pathlib import Path

from iris_measure import read_console
from iris_protocol import ARCHIVE, FILES, ROOT, digest, read_json, require

NAMES = ("Stage05", "Lag05", "Stage06", "Lag06")
DOC = ROOT / "Docs/ResearchPortal"


def compare(name, raw, control, archived):
    observed = read_console(raw, name)
    require(len(archived["bits"]) == len(control["bits"]) == 150, f"{name}: wrong reference length")
    for field in ("D", "S"):
        require(observed[field] == control[field] == archived[field], f"{name}: different {field}")
    changed = []
    errors = 0
    for i, (actual, expected, original) in enumerate(zip(observed["bits"], control["bits"], archived["bits"]), 1):
        require(actual == expected, f"{name}: object {i}, expected {expected}, received {actual}")
        if actual != original:
            changed.append(i)
        errors += int(actual) != int(51 <= i <= 100)
    require(errors == control["errors"] and changed == control["changed"], f"{name}: wrong archive comparison")
    return dict(**observed, errors=errors, changed=changed, sha256=digest(raw))


def verify(console, folders):
    controls = read_json(DOC / "IrisPairs.json", "Windows controls")
    archive = read_json(ARCHIVE, "author records")["authorRecords"]
    build = read_json(DOC / "CoherentBuild.json", "paired build")
    programs = {"linux": "Bin/Platform/Linux/NeuroModelerConsole",
                "windows": "Bin/Platform/Win/NeuroModelerConsole.exe"}
    source = digest(console.read_bytes())
    matches = [k for k, path in programs.items() if build["systems"][k]["programs"][path] == source]
    require(len(matches) == 1 and build["version"] == controls["version"], "unexpected console build")
    require(len(folders) == 4 and {p.name for p in folders} == set(NAMES), "expected four named projects")
    projects = {}
    for folder in folders:
        name = folder.name
        control = controls["projects"][name]
        keys = (*FILES, "patterns.json") if name.startswith("Lag") else FILES
        inputs = {k: digest((folder / k).read_bytes().replace(b"\r\n", b"\n")) for k in keys}
        require(inputs == control["inputs"], f"{name}: wrong input files")
        require([p.name for p in folder.glob("output_data*.txt")] == ["output_data1.txt"],
                f"{name}: expected one recognition result")
        output = folder / "output_data1.txt"
        row = compare(name, output.read_bytes(), control, archive[int(name[-2:])-1])
        projects[name] = dict(inputs=inputs, output=output.name, **row)
    return dict(version=build["version"], os=matches[0], console=source, projects=projects)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("console", type=Path)
    parser.add_argument("projects", type=Path, nargs=4)
    args = parser.parse_args()
    print(json.dumps(verify(args.console, args.projects), indent=2))
