"""Independent U05.12 audit of saved maps, probes, choices and deadline rows.

On the comparison server run python3 tools/crosscheck.py work/series12.
Only one panel of four maps is resident at a time. This check uses no
decision, masking, thresholding or counting functions from the main analysis.
"""
from collections import Counter, defaultdict
import csv
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
from settings import PANELS


OLD = Path("../U05-09/work/series09")
MODES = ("A00", "N20", "M20")
VARIANTS = ("new_old", "new_k2", "back_old", "back_k2")
CHANGES = ("shift12", "shift73")
SCENARIOS = ("source", "before", *(m+"_"+v for m in MODES for v in VARIANTS),
             *(m+"_"+v for v in CHANGES for m in MODES))
GAINS = ("12", "16")
IDS = {f"T{gain}{i:02d}" for gain in GAINS for i in range(1, 29)}
SAMPLES = {"regular": "new_k2", "shift12": "shift12", "shift73": "shift73"}
PROBES = {"A": 0, "U": 0, "C": 1, "P": 5, "G": 5}
DEADLINES = (*range(540, 641), 1020)
REQUESTS = tuple(product(DEADLINES, PROBES, "NM"))
SILENT = 1600
SIGNS = ("mm", "mp", "pm", "pp")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    report = json.loads(path.read_text())
    require(report["ok"], str(path))
    return report


def masks(points):
    """Construct the squares by slicing. Reject the 20 reused points only on regular data."""
    near, excluded, corners, outside = [np.zeros((459, 419), dtype=bool) for _ in range(4)]
    outside[:] = True
    for x, y in points:
        u, v = x-41, y-81
        near[u-20:u+21, v-20:v+21] = True
        excluded[u, v] = True
        for r, c in product((u-20, u+20), (v-20, v+20)):
            corners[r, c] = True
        outside[max(0, u-59):u+60, max(0, v-59):v+60] = False
    regular = near & ~excluded & ~corners
    require((near.sum(), excluded.sum(), corners.sum(), regular.sum()) == (6724, 4, 16, 6704)
            and not (near & outside).any(), "positive squares")
    return dict(positive=near, centers=excluded, corners=corners, remaining=regular,
                far=outside, middle=~(near | outside))


def match_observations(key, point, array, terminal, meta, shift, uncertain):
    """Look up individual first crossings at all directly measured grid points."""
    x, y = point
    i = int(key[-2:])
    points = [(x, y), *((x+dx, y+dy) for dx, dy in product((-20, 20), repeat=2)),
              (y, x), (41, 81)]
    labels = [f"refP{i}", *(f"corner{i}_{s}" for s in SIGNS), f"refN{i}", "edge1"]
    checks = Counter()
    require(meta["aliases"] == terminal["aliases"], key+" aliases")
    for name in SCENARIOS:
        row = meta["scenarios"][name]
        ticks = array[SCENARIOS.index(name)]
        for a, b, low, measured, high, full, gap in row["sensitive_points"]:
            require(low <= measured == ticks[a-41, b-81] <= high and low <= full <= high,
                    key+name+" uncertain point")
            uncertain.append([key, name, a, b, low, measured, high, full, gap])
        if name == "source":
            continue
        if name == "before":
            sample, j = terminal["before"], 0
        else:
            mode, variant = name.split("_", 1)
            owner = terminal["aliases"][mode]
            record = terminal[mode]
            require(record["shift"]-terminal["new_shift"] == row["extra"], key+name+" offset")
            if owner != mode:
                require(np.array_equal(ticks, array[SCENARIOS.index(owner+"_"+variant)])
                        and row["overlaps"] == 0, key+name+" alias")
            if variant in CHANGES:
                require(row["threshold"] == record["bounds"][3], key+name+" shifted K2")
                if row["admitted"]:
                    values = [int(ticks[a-41, b-81]) for a, b in points[1:5]]
                    require(values == record[variant], key+name+" shifted corners")
                    checks["shift"] += 4*int(mode == owner)
                else:
                    require(np.all(ticks == SILENT) and not record[variant], key+name+" refused")
                continue
            sample = record["back" if variant.startswith("back") else "trace"]
            j = int(variant.endswith("k2"))
            t = sample["first"][f"shiftP{i}"][j]
            shift[key[1:3]][name] += int(t is not None and 557 <= t <= 1057)
        require(row["threshold"] == sample["thresholds"][j]
                and row["admitted"] == sample["admitted"][j], key+name+" threshold")
        if not row["admitted"]:
            require(np.all(ticks == SILENT), key+name+" refused")
            continue
        for (u, v), label in zip(points, labels, strict=True):
            t = sample["first"][label][j]
            require(ticks[u-41, v-81] == (SILENT if t is None else t), key+name+label)
        checks["normal"] += len(labels)*int("alias" not in row)
    return checks, [int(array[SCENARIOS.index("before"), a-41, b-81]) for a, b in points[:5]]


def choices(root, key, plans, terminal, probes):
    """Reconstruct structural costs from the initial measurements on the saved tree."""
    first = plans["A00"]["history"][0]
    ref = list(map(int, (OLD/("D"+key[-2:])/"reference.tsv").read_text(encoding="utf-8-sig").split()))
    z = [a-r for a, r in zip(first["arrivals"], ref, strict=True)]
    start = first["before"]
    low = max(0, max(1+v-b for v, b in zip(z, start, strict=True)))
    high = min(low+20, 1599-max(ref), min(641+v-b for v, b in zip(z, start, strict=True)))
    require(low == terminal["new_shift"] <= high and first["c"] == terminal["old_shift"],
            key+" shift bounds")
    costs, representatives = {}, {}
    for h in range(low, high+1):
        diff = [abs(h-v) for v in z]
        costs[h] = (3+max(abs(first["c"]-h), *diff), sum(diff))
    for mode in MODES:
        row, state = plans[mode], terminal[mode]
        h = row["offset"]
        end = [b+h-v for b, v in zip(start, z, strict=True)]
        require(row["aligned"] and h == state["shift"] and
                row["final"] == end == [p[4] for p in state["paths"]] and
                costs[h] == (row["demonstrations"], row["edits"]), key+mode+" alignment")
        require(representatives.setdefault(h, mode) == terminal["aliases"][mode],
                key+mode+" representative")
    chosen = {}
    with (root/key/"choices.tsv").open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src, delimiter="\t"):
            d, strategy, order = int(row["deadline"]), row["strategy"], row["order"]
            req = d, strategy, order
            values = probes[:PROBES[strategy]]
            if values:
                margin = d-int(strategy == "G")*2
                slack = min([20]+[max(0, margin-t) if 520 <= t <= 1020 else 0 for t in values])
            else:
                slack = 20 if strategy == "U" else 0
            candidates = range(low, min(high, low+slack)+1)
            h = min(candidates, key=lambda a: costs[a] if order == "N" else costs[a][::-1])
            mode = representatives[h]
            require(req not in chosen and row["mode"] == mode and int(row["slack"]) == slack
                    and int(row["offset"]) == h and costs[h] == (int(row["steps"]), int(row["edits"]))
                    and list(map(int, row["final"].split(","))) == plans[mode]["final"],
                    f"{key} choice {req}")
            chosen[req] = mode
    require(set(chosen) == set(REQUESTS), key+" schedule")
    return chosen


def check_group(arrays, records, regions, row, name):
    index = SCENARIOS.index(name)
    t = np.minimum.reduce([arr[index] for arr in arrays])
    n = sum(r["scenarios"][name]["admitted"] for r in records)
    wrong = (t < 520) | (t > 1020)
    hits = t != SILENT
    result = dict(admitted=n, refused=4-n, incomplete=int(n < 4))
    for region in ("positive", "middle", "far"):
        result[region+"_size"] = int(regions[region].sum())
    for region in ("positive", "centers", "corners", "remaining"):
        field = "misses" if region == "positive" else region
        result[field] = int(wrong[regions[region]].sum()) if n else None
    result["far"] = int(hits[regions["far"]].sum()) if n else None
    result["intermediate"] = int(hits[regions["middle"]].sum()) if n else None
    result["passed"] = n == 4 and not (result["misses"] or result["far"])
    require(all(row[k] == v for k, v in result.items()), name+" standard window")
    if name in ("source", "A00_new_k2"):
        require(result["passed"], name+" control")
    return result


def transitions(left, right):
    """Number of cells with 520 <= left <= D < right < 1600 for every D."""
    valid = (left >= 520) & (left < right) & (right < SILENT)
    return (np.searchsorted(np.sort(left[valid]), DEADLINES, side="right")
            - np.searchsorted(np.sort(right[valid]), DEADLINES, side="right"))


def compare_deadlines(code, sample, variant, mask, arrays, records, selections, plans, totals):
    """Count first events at all deadlines for each distinct four-model combination."""
    def indices(modes):
        return tuple(SCENARIOS.index(m+"_"+variant) for m in modes)

    def first(modes):
        return np.minimum.reduce([a[j][mask] for a, j in zip(arrays, indices(modes), strict=True)])

    def policy(request):
        return tuple(selection[request] for selection in selections)

    reference = first(("A00",)*4)
    unlimited = {order: first(policy((540, "U", order))) for order in "NM"}
    cache = {}
    for d, strategy, order in REQUESTS:
        modes = policy((d, strategy, order))
        token = modes, order
        if token not in cache:
            ticks = first(modes)
            admitted = all(r["scenarios"][m+"_"+variant]["admitted"]
                           for r, m in zip(records, modes, strict=True))
            silent = int((ticks == SILENT).sum())
            early = int((ticks < 520).sum())
            late = len(ticks)-silent-np.searchsorted(np.sort(ticks), DEADLINES, side="right")
            cache[token] = (len(ticks), silent, early, late, transitions(reference, ticks),
                            transitions(ticks, unlimited[order]), admitted)
        size, silent, early, late, added, prevented, admitted = cache[token]
        j = DEADLINES.index(d)
        cost = [p[m] for p, m in zip(plans, modes, strict=True)]
        output = totals[code, sample, d, strategy, order]
        output.update(size=size, silent=silent, early=early, late=int(late[j]), added=int(added[j]),
                      prevented=int(prevented[j]), ok_groups=int(admitted and not (early or silent or late[j])),
                      probes=4*PROBES[strategy], growth=sum(x["demonstrations"] for x in cost),
                      edits=sum(x["edits"] for x in cost),
                      extra_links=sum(sum(x["final"])-sum(p["A00"]["final"])
                                      for x, p in zip(cost, plans, strict=True)))


def verify_csv(path, expected):
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        for row in rows:
            key = row["gain"], row["sample"], int(row["deadline"]), row["strategy"], row["order"]
            require(key in expected and key not in seen, f"{path} unexpected or repeated {key}")
            for name, value in expected[key].items():
                require(int(row[name]) == value, f"{path} {key} {name} has {row[name]}, expected {value}")
            seen.add(key)
    require(seen == set(expected) and len(seen) == 2*3*102*5*2, "deadline coverage")
    return len(seen)


def verify(root, active, terminal, grid, summary):
    require(tuple(grid["scenarios"]) == tuple(summary["scenarios"]) == SCENARIOS and
            grid["cells"] == summary["cells"] == len(IDS)*20*459*419, "map coverage")
    require(active["active"] and active["series"] == active["matched_integer"] == 168 and
            active["choices"] == len(IDS)*len(REQUESTS) and not terminal["partial"], "replay coverage")
    require(all(set(s["models"]) == IDS for s in (active, terminal, grid)), "model IDs")
    probes = {}
    with Path("protocol/probes.tsv").open() as f:
        for line in f:
            name, *times = line.split()
            require(name not in probes and len(times) == 5, "probe IDs")
            probes[name] = list(map(int, times))
    require(set(probes) == IDS, "probe coverage")
    expected, shifted, overlaps, uncertain = defaultdict(Counter), defaultdict(Counter), Counter(), []
    with np.load(root/"grid.npz", allow_pickle=False) as archive, np.load(OLD/"grid.npz", allow_pickle=False) as old:
        require(set(archive.files) == IDS, "array IDs")
        for code in GAINS:
            groups = defaultdict(list)
            for panel, (start, cycle) in PANELS.items():
                keys = [f"T{code}{i:02d}" for i in range(start, start+4)]
                points = list(zip(cycle, cycle[1:]+cycle[:1], strict=True))
                regions = masks(points)
                arrays = [archive[k] for k in keys]
                records = [grid["models"][k] for k in keys]
                plans = [active["models"][k] for k in keys]
                selections = []
                for key, point, array, record, plan in zip(keys, points, arrays, records, plans, strict=True):
                    require(array.shape == (20, 459, 419) and 0 <= array.min() <= array.max() <= SILENT,
                            key+" map range")
                    for scenario, field in (("source", "old"), ("A00_new_k2", "new")):
                        require(np.array_equal(array[SCENARIOS.index(scenario)], old[record[field]][1]),
                                key+" "+scenario+" U05.09")
                    data = terminal["models"][key]
                    counts, measured = match_observations(key, point, array, data, record, shifted, uncertain)
                    overlaps.update(counts)
                    sensor = (root/key/"probes.tsv").read_text(encoding="utf-8-sig").split()
                    require(sensor[0] == key and measured == probes[key] == list(map(int, sensor[1:])),
                            key+" observed probes")
                    selections.append(choices(root, key, plan, data, measured))
                for name in SCENARIOS:
                    item = summary["groups"][code][panel][name]
                    groups[name].append(check_group(arrays, records, regions, item, name))
                for sample, variant in SAMPLES.items():
                    mask = regions["remaining" if sample == "regular" else "positive"]
                    compare_deadlines(code, sample, variant, mask, arrays, records, selections, plans, expected)
            for name, rows in groups.items():
                total = summary["totals"][code]["all"][name]
                for field in rows[0]:
                    values = [r[field] for r in rows]
                    require(total[field] == (None if None in values else sum(values)),
                            f"{code} {name} {field} aggregate")
    require(overlaps["normal"] == grid["overlaps"] == summary["overlaps"] and
            overlaps["shift"] == grid["shift_overlaps"] == summary["shift_overlaps"] == terminal["shifted_trials"],
            "direct record counts")
    checked = verify_csv(root/"deadlines.csv", expected)
    return checked, shifted, uncertain


def main(root):
    active, terminal, grid, summary = [read(root/(k+".json")) for k in ("replay", "terminal", "grid", "maps")]
    require(read(Path("domain/centers.json"))["samples"] == active["cases"] == 56, "center control")
    require(terminal["structures"] == grid["structures"], "terminal structures")
    checked, shift, uncertain = verify(root, active, terminal, grid, summary)
    episodes = (active["demonstrations"] + terminal["checked_trials"]
                + terminal["first_checked"] + terminal["shifted_trials"])
    stats = dict(ok=True, cases=len(IDS), series=active["series"], choices=active["choices"],
                 episodes=episodes, ticks=SILENT*episodes, training=active["demonstrations"],
                 calibration=terminal["checked_trials"], firing=terminal["first_checked"],
                 shifted=terminal["shifted_trials"], cells=grid["cells"], overlaps=grid["overlaps"],
                 shift_overlaps=grid["shift_overlaps"], sensitive=len(uncertain),
                 structures=grid["structures"], checked_rows=checked)
    with (root/"crosscheck.json").open("x") as out:
        json.dump(dict(stats, shift=shift, sensitive_points=uncertain), out, indent=2)
        out.write("\n")
    print(stats)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
