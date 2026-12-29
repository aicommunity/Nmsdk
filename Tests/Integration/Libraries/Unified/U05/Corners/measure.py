"""U05.04 native controls. On user-X99 run python3 tools/measure.py work/series04."""
import csv
import json
import sys
from pathlib import Path

import numpy as np


TICKS, WIDTH = 1600, 20
PANELS = {
    "old": (1, (120, 320, 220, 420)),
    "fresh": (5, (145, 355, 235, 405)),
    "new01": (9, (130, 340, 245, 425)),
    "new02": (13, (168, 378, 268, 438)),
    "new03": (17, (115, 291, 193, 393)),
    "new04": (21, (156, 326, 211, 416)),
}
RULES = ("K1", "K2", "K3")
MOVES = {f"{line}{d:+d}": (d, 0) if line == "A" else (0, d)
         for line in "AB" for d in (-32, -5, 5, 32)}
# The ++ corner of the own target already covers X+20.
MOVES.update({f"X+{d}": (d, d) for d in (10, 30, 60)})
CORNERS = {"mm": (-20, -20), "mp": (-20, 20), "pm": (20, -20), "pp": (20, 20)}
COUNTS = ("response", "timely", "first_timely", "strict", "early", "late", "repeat",
          "truncated", "count")


def require(test, detail):
    if not test:
        raise ValueError(detail)


def stimuli(i, centers):
    tests = {}
    for j, (a, b) in centers.items():
        tests[f"refP{j}"] = (20, a, 520, 60, b, 520)
        tests[f"refN{j}"] = (20, b, 520, 60, a, 520)
    own = tests[f"refP{i}"]
    tests[f"shiftP{i}"] = tuple(t+37 for t in own)
    for name, (da, db) in MOVES.items():
        tests[name] = (20, own[1]+da, 520, 60, own[4]+db, 520)
    for j, (a, b) in centers.items():
        for suffix, (da, db) in CORNERS.items():
            tests[f"corner{j}_{suffix}"] = (20, a+da, 520, 60, b+db, 520)
    blank = (None,) * 3
    inputs = dict(tests, quiet=blank*2, lineA=own[:3]+blank, lineB=blank+own[3:])
    for k in range(6):
        inputs[f"drop{k+1}"] = own[:k] + (None,) + own[k+1:]
    require(len(tests) == 36 and len(set(inputs.values())) == 45, f"stimulus collision {i}")
    levels = {}
    for name, ticks in inputs.items():
        wave = np.zeros((TICKS, 2), dtype=np.uint8)
        for j in (0, 1):
            seq = [t for t in ticks[3*j:3*j+3] if t is not None]
            require(all(b-a > WIDTH for a, b in zip(seq, seq[1:])), f"{i} {name} merged pulses")
            for t in seq:
                require(0 <= t <= TICKS-WIDTH, f"{i} {name} bad tick")
                wave[t:t+WIDTH, j] = 1
        levels[name] = wave
    return levels, list(tests), own


def read_native(folder, levels, labels, active):
    fired = {f"{rule.lower()}_{n}": n for rule, ok in zip(RULES, active) if ok for n in labels}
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


def geometry(folder, own):
    with (folder/"paths.tsv").open(encoding="utf-8-sig", newline="") as f:
        paths = [tuple(map(int, row)) for row in csv.reader(f, delimiter="\t")]
    expected = sorted((12 if j < 3 else 73, 520-t) for j, t in enumerate(own))
    require(all(len(p) == 5 for p in paths) and sorted(p[:2] for p in paths) == expected,
            f"{folder} paths")
    require(all(1 <= d <= 144 and 1 <= s <= 8 and 1 <= a <= 641 for _, _, d, s, a in paths),
            f"{folder} path bounds")
    return dict(dendrite_segments=sum(p[2] for p in paths), soma_segments=len(paths),
                contacts=sum(p[3] for p in paths), axon_links=sum(p[4] for p in paths))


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


def summarize(rule, models, union, pos, neg, corners, distances):
    rows = {k: [] for k in ("own", "other", "negative", "shift", "small", "large", "joint",
                            "own_corners", "other_corners")}
    for i, events in models.items():
        rows["own"].append(events[f"refP{i}"])
        rows["other"].extend(events[n] for n in pos if n != f"refP{i}")
        rows["negative"].extend(events[n] for n in neg)
        rows["shift"].append(events[f"shiftP{i}"])
        for name, (da, db) in MOVES.items():
            field = "joint" if da and db else ("small" if abs(da+db) == 5 else "large")
            rows[field].append(events[name])
        for n in corners:
            field = "own_corners" if n.startswith(f"corner{i}_") else "other_corners"
            rows[field].append(events[n])
    combined = {n: spikes(n, wave) for n, wave in union.items()} if models else {}
    overall = totals([event for field in rows.values() for event in field])
    require(overall["evaluated"] == 36*len(models), "trial count")

    def pooled(names):
        return totals([combined[n] for n in names if combined])

    return dict(rule=rule, admitted=len(models), refused=4-len(models), all_trials=overall,
                rows={k: totals(values) for k, values in rows.items()},
                moves={n: totals([e[n] for e in models.values()]) for n in MOVES},
                own_by_corner={s: totals([e[f"corner{i}_{s}"] for i, e in models.items()])
                               for s in CORNERS},
                combined=combined, combined_positive=pooled(pos), combined_negative=pooled(neg),
                combined_corners=pooled(corners),
                combined_by_corner={s: pooled([n for n in corners if n.endswith("_"+s)])
                                    for s in CORNERS},
                combined_far_swaps=pooled([n for n in neg if distances[n] >= 60]))


def measure_panel(root, start, cycle, models):
    centers = {i: (a, b) for i, (a, b) in enumerate(zip(cycle, cycle[1:]+cycle[:1]), start)}
    pos = [f"refP{i}" for i in centers]
    neg = [f"refN{i}" for i in centers]
    corners = [f"corner{i}_{s}" for i in centers for s in CORNERS]
    distances = {f"refN{i}": min(max(abs(b-x), abs(a-y)) for x, y in centers.values())
                 for i, (a, b) in centers.items()}
    union = [{n: np.zeros(TICKS, dtype=bool) for n in pos+neg+corners} for _ in RULES]
    native = [{} for _ in RULES]
    resources = []
    for i in centers:
        key = f"V20{i:02d}"
        folder = root/key
        levels, labels, own = stimuli(i, centers)
        costs = geometry(folder, own)
        resources.append(costs)
        lines = (folder/"threshold.tsv").read_text(encoding="utf-8-sig").splitlines()
        require(len(lines) == 1, f"{key} threshold rows")
        bounds = list(map(float, lines[0].split("\t")))
        require(len(bounds) == 9 and np.isfinite(bounds).all(), f"{key} bounds")
        thresholds = bounds[2::3]
        active = [th != 1 for th in thresholds]
        data = read_native(folder, levels, labels, active)
        output = {}
        models[key] = dict(bounds=bounds, admitted=active, resources=costs, output=output)
        for k, rule in enumerate(RULES):
            if not active[k]:
                continue
            events = native[k][i] = output[rule] = {}
            for name in labels:
                wave = data[f"{rule.lower()}_{name}"][:, 3].astype(bool)
                events[name] = spikes(name, wave)
                first = np.flatnonzero(data[name][:, 2] >= thresholds[k])[:1].tolist()
                require(events[name]["fronts"][:1] == first, f"{key} {rule} {name} first spike")
                if name in union[k]:
                    union[k][name] |= wave
    return dict(resources={k: sum(row[k] for row in resources) for k in resources[0]},
                swap_distances=distances,
                rules=[summarize(rule, native[k], union[k], pos, neg, corners, distances)
                       for k, rule in enumerate(RULES)])


def main(root):
    out = dict(groups={}, models={}, first_checked=0)
    print("panel rule admitted own_strict shift_strict ownCorners_firstIn ORcorners_firstIn "
          "ORcorners_strict ORtargets_strict ORswaps_any ORfarSwaps_any ORfarSwaps_N "
          "allEarly allLate allRepeat ORcorners_repeat")
    for panel, (start, cycle) in PANELS.items():
        summary = out["groups"][panel] = measure_panel(root, start, cycle, out["models"])
        for r in summary["rules"]:
            counts, rows = r["all_trials"], r["rows"]
            out["first_checked"] += counts["evaluated"]
            corners = r["combined_corners"]
            far = r["combined_far_swaps"]
            print(panel, r["rule"], r["admitted"], rows["own"]["strict"], rows["shift"]["strict"],
                  rows["own_corners"]["first_timely"], corners["first_timely"], corners["strict"],
                  r["combined_positive"]["strict"], r["combined_negative"]["response"],
                  far["response"], far["evaluated"], counts["early"], counts["late"],
                  counts["repeat"], corners["repeat"], flush=True)
    out["checked_models"] = len(out["models"])
    require(out["checked_models"] == 24, "incomplete panels")
    out["ok"] = True
    with (root/"summary.json").open("x", encoding="utf-8") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
