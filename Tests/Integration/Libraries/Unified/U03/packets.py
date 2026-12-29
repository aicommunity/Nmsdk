"""Prepare U03 from U02 on the packet node. Only packet-input.txt goes to the learner.

Verification compares first crossings, including silence, with historical discharges.
It does not establish that the trained neuron would never discharge a second time.
"""
import ast
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import sys


U02 = Path("../U02")
WORK = Path("work")
INPUT = WORK / "packet-input.txt"
REFERENCE = WORK / "packet-ref.json"
OUTPUT = WORK / "packet-out.txt"
SUMMARY = Path("summary/packet.json")
TOL = 1e-10
ROLES = ("train", "calibration", "repeat", "boundary", "remote", "positive")
GROUPS = "9b3cba475abc595e7f2ec5a06ea80a783dada67bcb2c7c86cdfa536e19f9ac7a"
PACKETS = "2c7585808ead24b915c7884665e7a29a4b8507c219dd54fa43c67f2ad6b66e59"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def distance(t, goal):
    return max(abs(t[1] - goal[1]), abs(t[2] - goal[2]))


def delivered(groups, data):
    """Reconstruct each four-edge packet from its own physical 1600-tick window."""
    names = {f"{series}{i:02}" for series in "GH" for i in range(1, 17)}
    require(set(groups) == names, "unexpected G/H tasks")
    result = {}
    for line in data.splitlines():
        record = json.loads(line)
        name = record["case"]
        require(name in names and name not in result, f"invalid case {name}")
        batch = groups[name]
        nominal = [p for role in ROLES for p in batch[role]]
        n = len(batch["train"])
        require([len(batch[k]) for k in ROLES[1:]] == [2, 1, 16, 16, 9], name)
        edges, = record["measured"]
        require(record["samples"] == len(nominal) and len(edges) == 4 * len(nominal),
                f"{name} sample count")
        require(all(type(t) is int and w == 20 for t, w in edges), f"{name} pulse width")
        actual = [tuple(t - 1600 * i for t, _ in edges[4*i:4*i+4]) for i in range(len(nominal))]
        require(actual == list(map(tuple, nominal)), f"{name} mismatched input")
        require(all(t[0] == 20 and t[-1] == 520 and
                    min(b - a for a, b in zip(t, t[1:])) >= 40 for t in actual), f"{name} grid")
        teach, test = actual[:-42], actual[-42:]
        goal = test[0]
        require(goal in teach[:n] and len(set(teach + test[1:])) == len(actual) - 1,
                f"{name} split overlap")
        require(all(distance(t, goal) in (0, 10, 30) for t in teach[:n]), f"{name} rings")
        require(all(distance(t, goal) <= 10 or distance(t, goal) >= 30 for t in teach),
                f"{name} ambiguous label")
        require(all(30 <= distance(t, goal) <= 40 for t in test[1:17]) and
                all(distance(t, goal) > 40 for t in test[17:33]) and
                all(2 <= distance(t, goal) <= 10 for t in test[33:]), f"{name} controls")
        result[name] = n, teach, test
    require(set(result) == names, "missing measured tasks")
    return result


def prepare_data():
    hashes = {}

    def read(name):
        data = (U02 / name).read_bytes()
        hashes[name] = sha(data)
        return data

    def rows(name):
        return csv.DictReader(read(name).decode("utf-8-sig").splitlines(), delimiter=";")

    groups, packets = read("work/groups.json"), read("work/packets.jsonl")
    require(hashes["work/groups.json"] == GROUPS and hashes["work/packets.jsonl"] == PACKETS,
            "U02 measurements changed")
    cases = delivered(json.loads(groups), packets)
    assignments = {}
    presentations = defaultdict(list)
    searches = defaultdict(list)
    for series, table in (("G", "attempts"), ("H", "assignments")):
        for r in rows(f"frozen/ref/{series}-{table}.csv"):
            require(r["source"] not in assignments, "duplicate assignment")
            assignments[r["source"]] = r
        for table, records in (("presentations", presentations), ("search", searches)):
            for r in rows(f"frozen/ref/{series}-{table}.csv"):
                records[r["source"]].append(r)

    expected = {name + arm + "-" + variant for name in cases for arm in ("DT3", "AT3")
                for variant in (["base"] if name[0] == "G" else
                                ["h_base", "h_pair" if arm == "DT3" else "h_groups"])}
    lines, refs = [], []
    for index, row in enumerate(rows("work/check.csv"), 1):
        src = row["source"]
        require(src in expected, f"unexpected or duplicate source {src}")
        expected.remove(src)
        a = assignments[src]
        task, arm, variant = a["task"], a["arm"], a["variant"]
        require(src == task + arm + "-" + variant and a["method"] == arm[0], src)
        n, teach, test = cases[task]
        goal = test[0]
        require(goal == (20, int(a["t2"]), int(a["t3"]), 520) == ast.literal_eval(row["goal"]), src)
        axon, pair, groups = arm == "AT3", variant == "h_pair", variant == "h_groups"
        # No source name, site, threshold, expected result or test label in this stream.
        fields = [index, int(axon), int(pair), int(groups), n, len(teach)-n, len(test)]
        for t in teach:
            fields.extend((int(distance(t, goal) <= 10), *t))
        for t in test:
            fields.extend(t)
        lines.append(" ".join(map(str, fields)))

        require(row["same_path"] == row["same_purpose"] == row["selected"] == "True", src)
        require(a["state"] == row["state"] == row["ours"] in ("gap", "model"), src)
        ready = a["state"] == "model"
        passes = int(row["passes"])
        require([int(r["step"]) for r in searches[src]] == list(range(passes)), src)
        request = json.loads(a["request"])
        sites = request["unit_links"] if axon else [request["tip"], request["length"], request["site"], 1]
        require(tuple(sites) == ast.literal_eval(row["S"]), f"{src} selected sites")
        high, low = float(a["high"]), float(a["low"])
        require(math.isfinite(high) and math.isfinite(low) and ready == (high > low), src)
        threshold = float(a["theta"]) if ready else 0.
        require((low < threshold < high) if ready else not a["theta"], f"{src} threshold")
        observed = presentations[src]
        require(len(observed) == (42 if ready else 0), f"{src} controls")
        ticks = []
        for j, p in enumerate(observed):
            require(p["case"] == ("repeat" if j == 0 else f"i{j-1:02}"), f"{src} order")
            require((20, int(p["t2"]), int(p["t3"]), 520) == test[j], f"{src} stimulus {j}")
            require(p["label"] == ("accept" if distance(test[j], goal) <= 10 else "reject"), src)
            events = p["events"].split()
            ticks.append(int(events[0]) if events else -1)
        refs.append(dict(id=index, source=src, ready=int(ready), passes=passes, sites=sites,
                         high=high, low=low, threshold=threshold, first=ticks))
    require(not expected and len(refs) == 96 and sum(r["ready"] for r in refs) == 89
            and sum(r["passes"] for r in refs) == 330, "incomplete U02 reference")
    payload = ("\n".join(lines) + "\n").encode("ascii")
    return payload, dict(inputs_sha256=sha(payload), u02=hashes, records=refs)


def verify(ref, report):
    expected = {r["id"]: r for r in ref["records"]}
    differences = report["differences"]
    output = OUTPUT.read_bytes()
    report["output_sha256"] = sha(output)
    report.update(rows=0, ready=0, gap=0, passes=0, controls=0, matching_first=0,
                  max_error={k: 0. for k in ("high", "low", "threshold")})
    for line_no, line in enumerate(output.decode("ascii").splitlines(), 1):
        fields = line.split()
        try:
            index = int(fields[0])
            require(index in expected, "unknown or duplicate id")
            r = expected.pop(index)
            src = r["source"]
            report["rows"] += 1

            def compare(key, value, target, epsilon=0.):
                if abs(value - target) > epsilon:
                    differences.append(dict(id=index, source=src, field=key,
                                            expected=target, actual=value))

            ready, passes = int(fields[1]), int(fields[2])
            require(ready in (0, 1), "invalid ready flag")
            report["ready" if ready else "gap"] += 1
            report["passes"] += passes
            compare("ready", ready, r["ready"])
            compare("passes", passes, r["passes"])
            compare("fields", len(fields), 10 + 42 * ready)
            for i, key in enumerate(("high", "low", "threshold"), 3):
                value = float(fields[i])
                require(math.isfinite(value), "nonfinite " + key)
                report["max_error"][key] = max(report["max_error"][key], abs(value-r[key]))
                compare(key, value, r[key], TOL)
            for i, site in enumerate(r["sites"]):
                compare(f"s{i+1}", int(fields[6+i]), site)
            for j, (token, tick) in enumerate(zip(fields[10:], r["first"])):
                actual = int(token)
                report["controls"] += 1
                report["matching_first"] += int(actual == tick)
                compare("repeat" if j == 0 else f"i{j-1:02}", actual, tick)
        except (ValueError, IndexError) as exc:
            differences.append(dict(line=line_no, error=str(exc), record=line))
    for index, r in expected.items():
        differences.append(dict(id=index, source=r["source"], error="missing record"))


def main():
    if sys.argv[1:] == ["prepare"]:
        payload, ref = prepare_data()
        WORK.mkdir(exist_ok=True)
        require(not INPUT.exists() and not REFERENCE.exists(), "packet inputs already exist")
        with REFERENCE.open("xb") as file:
            file.write(encode(ref))
        with INPUT.open("xb") as file:
            file.write(payload)
        print("prepared", len(ref["records"]), "input SHA256", ref["inputs_sha256"])
        return 0
    if sys.argv[1:] != ["verify"]:
        raise SystemExit("usage: python3 tools/packets.py prepare|verify")
    report = dict(tolerance=TOL, differences=[])
    try:
        payload, ref = prepare_data()
        require(payload == INPUT.read_bytes(), "packet-input.txt differs from U02")
        require(encode(ref) == REFERENCE.read_bytes(), "packet-ref.json differs from U02")
        report.update(inputs_sha256=sha(payload), reference_sha256=sha(encode(ref)))
        verify(ref, report)
    except (OSError, ValueError, KeyError, TypeError, IndexError, SyntaxError) as exc:
        report["differences"].append(dict(error=str(exc)))
    report["ok"] = not report["differences"]
    SUMMARY.parent.mkdir(exist_ok=True)
    with SUMMARY.open("xb") as file:
        file.write(encode(report))
    print({k: v for k, v in report.items() if k != "differences"},
          "differences", len(report["differences"]))
    return int(not report["ok"])


if __name__ == "__main__":
    sys.exit(main())
