"""U05.03 native measures. Run on user-X99: python3 tools/measure.py work/series03."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

from equations import TICKS, WIDTH, read_paths


GROUPS = ("A", "H", "C10", "C20", "V10", "V20")
PANELS = {"old": (1, (120, 320, 220, 420, 120)),
          "fresh": (5, (145, 355, 235, 405, 145))}
MOVES = {f"{line}{d:+d}": (d, 0) if line == "A" else (0, d)
         for line in "AB" for d in (-5, 5, -32, 32)}
MOVES.update({f"X+{d}": (d, d) for d in (10, 20, 30, 60)})
COUNTS = ("response", "timely", "first_timely", "strict", "early", "late", "repeat",
          "truncated", "count")


def require(test, detail):
    if not test:
        raise ValueError(detail)


def stimuli(i, start, cycle):
    refs = {}
    for j, (a, b) in enumerate(zip(cycle, cycle[1:]), start):
        refs[f"refP{j}"] = (20, a, 520, 60, b, 520)
        refs[f"refN{j}"] = (20, b, 520, 60, a, 520)
    own = refs[f"refP{i}"]
    refs[f"shiftP{i}"] = tuple(t+37 for t in own)
    for name, (da, db) in MOVES.items():
        refs[name] = (20, own[1]+da, 520, 60, own[4]+db, 520)
    blank = (None,) * 3
    inputs = dict(refs, quiet=blank*2, lineA=own[:3]+blank, lineB=blank+own[3:])
    for k in range(6):
        inputs[f"drop{k+1}"] = own[:k] + (None,) + own[k+1:]
    require(len(refs) == 21 and len(set(inputs.values())) == 30, f"stimulus collision {i}")
    levels = {}
    for name, ticks in inputs.items():
        wave = np.zeros((TICKS, 2), dtype=np.uint8)
        for j, t in enumerate(ticks):
            if t is not None:
                wave[t:t+WIDTH, j//3] = 1
        levels[name] = wave
    return levels, list(refs), own


def read_native(folder, levels, labels, active):
    fired = {f"k{k}_{n}": n for k in (0, 1) if active[k] for n in labels}
    names = set(levels) | set(fired)
    data = {n: np.empty((TICKS, 4), dtype=float) for n in names}
    seen = {n: bytearray(TICKS) for n in names}
    with (folder/"trace.tsv").open(encoding="utf-8-sig", newline="") as src:
        rows = csv.reader(src, delimiter="\t")
        require(next(rows, None) == ["trial", "tick", "a", "b", "v", "out"], "trace header")
        for row in rows:
            if len(row) != 6:
                raise ValueError(f"{folder}:{rows.line_num} row width")
            n, t = row[0], int(row[1])
            if n not in seen or not 0 <= t < TICKS or seen[n][t]:
                raise ValueError(f"{folder}:{rows.line_num} unexpected or repeated sample")
            seen[n][t] = 1
            data[n][t] = row[2:]
    for n, trace in data.items():
        require(all(seen[n]) and np.isfinite(trace).all(), f"{folder}/{n} incomplete")
        require(np.array_equal(trace[:, :2], levels[fired.get(n, n)]), f"{folder}/{n} inputs")
        y = trace[:, 3]
        require(((y == 0) | (y == 1)).all(), f"{folder}/{n} nonbinary output")
        if n not in fired:
            require(not y.any() and trace[:, 2].max() < 1, f"{folder}/{n} subthreshold")
    return data


def spikes(name, wave):
    fronts = np.flatnonzero(np.diff(wave.astype(np.int8), prepend=0) == 1).tolist()
    delta = 37 if name.startswith("shift") else 0
    lo, hi = 520+delta, 1020+delta
    early = sum(t < lo for t in fronts)
    late = sum(t > hi for t in fronts)
    inside = len(fronts)-early-late
    return dict(fronts=fronts, count=len(fronts), response=int(bool(fronts)),
                timely=int(inside > 0), first_timely=int(bool(fronts) and lo <= fronts[0] <= hi),
                strict=int(inside == 1 and len(fronts) == 1 and not wave[-1]),
                repeat=max(0, len(fronts)-1), early=early, late=late, truncated=int(wave[-1]))


def totals(rows):
    return dict(evaluated=len(rows),
                **{k: sum(row[k] for row in rows) if rows else None for k in COUNTS})


def summarize(models, union, pos, neg):
    rows = {k: [] for k in ("own", "other", "negative", "shift", "small", "large", "joint")}
    for i, events in models.items():
        rows["own"].append(events[f"refP{i}"])
        rows["other"].extend(events[n] for n in pos if n != f"refP{i}")
        rows["negative"].extend(events[n] for n in neg)
        rows["shift"].append(events[f"shiftP{i}"])
        for name, (da, db) in MOVES.items():
            field = "joint" if da and db else ("small" if abs(da+db) == 5 else "large")
            rows[field].append(events[name])
    combined = {n: spikes(n, union[n]) for n in pos+neg} if models else {}
    overall = totals([event for field in rows.values() for event in field])
    require(overall["evaluated"] == 21*len(models), "trial count")
    return dict(admitted=len(models), refused=4-len(models), all_trials=overall,
                rows={k: totals(values) for k, values in rows.items()},
                moves={n: totals([e[n] for e in models.values()]) for n in MOVES},
                combined=combined, combined_positive=totals([combined[n] for n in pos if models]),
                combined_negative=totals([combined[n] for n in neg if models]))


def measure_panel(root, group, start, cycle, models):
    indices = range(start, start+4)
    pos = [f"refP{i}" for i in indices]
    neg = [f"refN{i}" for i in indices]
    union = [{n: np.zeros(TICKS, dtype=bool) for n in pos+neg} for _ in range(2)]
    native = [{}, {}]
    resources = []
    for i in indices:
        key = f"{group}{i:02d}"
        folder = root/key
        levels, labels, own = stimuli(i, start, cycle)
        paths = read_paths(folder/"paths.tsv")
        expected = sorted((12 if j < 3 else 73, 520-t) for j, t in enumerate(own))
        require(sorted((p.address, p.target_lag) for p in paths) == expected, f"{key} lags")
        costs = dict(dendrite_segments=sum(p.length for p in paths), soma_segments=len(paths),
                     contacts=sum(p.contacts for p in paths), axon_links=sum(p.delay for p in paths))
        resources.append(costs)
        lines = (folder/"threshold.tsv").read_text(encoding="utf-8-sig").splitlines()
        require(len(lines) == 1, f"{key} threshold rows")
        bounds = list(map(float, lines[0].split("\t")))
        require(len(bounds) == 6 and np.isfinite(bounds).all(), f"{key} bounds")
        active = [bounds[j] != 1 for j in (2, 5)]
        data = read_native(folder, levels, labels, active)
        output = {}
        models[key] = dict(bounds=bounds, admitted=active, resources=costs, output=output)
        for k, threshold in enumerate((bounds[2], bounds[5])):
            if not active[k]:
                continue
            events = native[k][i] = output[f"K{k}"] = {}
            for name in labels:
                wave = data[f"k{k}_{name}"][:, 3].astype(bool)
                events[name] = spikes(name, wave)
                first = np.flatnonzero(data[name][:, 2] >= threshold)[:1].tolist()
                require(events[name]["fronts"][:1] == first, f"{key} K{k} {name} first spike")
                if name in union[k]:
                    union[k][name] |= wave
    return dict(resources={k: sum(row[k] for row in resources) for k in resources[0]},
                rules=[summarize(native[k], union[k], pos, neg) for k in (0, 1)])


def main(root):
    out = dict(groups={}, models={}, first_checked=0)
    print("group panel K admitted own! shift! other neg small large X10 X20 X30 X60 ORpos! ORneg early late repeat")
    for group in GROUPS:
        panels = out["groups"][group] = {}
        for panel, (start, cycle) in PANELS.items():
            summary = panels[panel] = measure_panel(root, group, start, cycle, out["models"])
            for k, r in enumerate(summary["rules"]):
                counts, rows = r["all_trials"], r["rows"]
                out["first_checked"] += counts["evaluated"]
                print(group, panel, k, r["admitted"], rows["own"]["strict"], rows["shift"]["strict"],
                      *(rows[n]["response"] for n in ("other", "negative", "small", "large")),
                      *(r["moves"][f"X+{d}"]["response"] for d in (10, 20, 30, 60)),
                      r["combined_positive"]["strict"], r["combined_negative"]["response"],
                      counts["early"], counts["late"], counts["repeat"])
    out["checked_models"] = len(out["models"])
    require(out["checked_models"] == 48, "incomplete panels")
    out["ok"] = True
    with (root/"summary.json").open("x", encoding="utf-8") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
