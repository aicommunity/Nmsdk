"""Extract only the differing numbers from the six archived project-save reports."""
import argparse
from collections import Counter
import csv
from pathlib import Path

import compare_saved as saved
from layout import load, measure, require


COLUMNS = ("project", "property", "element_1based", "windows", "linux",
           "linux_minus_windows", "relative_difference")


def evidence(paths, proof):
    reports = [paths / name for name in proof]
    require(all(measure(path)[1] == proof[path.name] for path in reports),
            "Trial files differ from the recorded comparison")
    return reports


def collect(windows, linux):
    record = load(saved.DOCS / "ReopeningChecks.json")
    win, retry = saved.win(evidence(windows, record["trials"]["windows"]))
    lin = saved.lin(evidence(linux, record["trials"]["linux"]))
    require(retry == record["retried"] and win.keys() == lin.keys()
            and len(win) == record["projects"], "Changed project set")
    expected = record["platforms"]
    fields = Counter()
    rows = []
    for project in expected["affectedProjects"]:
        ini = project.rsplit("/", 1)[1]
        a, b = [saved.graph.read(group[project], ini) for group in (win, lin)]
        # The 10 ms technical run ends before the first input in all these models.
        choice = project.split("/")[-2]
        for graph in (a, b):
            p = graph["parameters"]
            flags = [p["Model.Subject/" + k][1] for k in
                     ("UseAutoPreset", "UseDiscreteStart", "RefinedSynapseLock", "IsNeedToTrain")]
            require(choice in ("B", "C") and graph["frequency"] == "2000"
                    and flags == ["1", "0", "0", "1" if choice == "C" else "0"],
                    "Changed learning settings in " + project)
            delays = [p[f"Model.Subject.Source{i}/Delay"][1][0] for i in range(1, 6)]
            require(min(delays) >= 0.1 > record["consoleSeconds"], "Unexpected stimulus")
        keys = saved.graph.compare(a, b)["parameters"]["changed"]
        left, right = a["parameters"], b["parameters"]
        metrics = saved.graph.numeric_changes(left, right, keys)
        require(not metrics["other"] and metrics["numbers"], "Unexpected parameter kind")
        for key in keys:
            fields[key.rsplit("/", 1)[-1]] += 1
            for index, (x, y) in enumerate(zip(left[key][1], right[key][1]), 1):
                if x != y:
                    rows.append((project, key, index, x, y, y-x, abs(y-x) / max(abs(x), abs(y))))
    require(fields == expected["changedFields"] and len(rows) == expected["changedNumbers"]
            and max(r[-1] for r in rows) == expected["maxRelative"], "Saved comparison mismatch")
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--windows", type=Path, required=True, help="directory with the four ZIP reports")
    cli.add_argument("--linux", type=Path, required=True, help="directory with JSON and TGZ reports")
    cli.add_argument("--output", type=Path, required=True, help="new CSV file outside the source tree")
    args = cli.parse_args()
    values = collect(args.windows, args.linux)
    with args.output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(values)
    print(f"{len(values)} differences from {len(set(r[0] for r in values))} projects")
