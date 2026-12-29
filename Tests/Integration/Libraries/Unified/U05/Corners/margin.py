"""U05.04 numerical margins at the three previously frozen thresholds.

On the comparison server: python3 tools/margin.py work/series04
No threshold is selected here. The bounds apply to individual neurons,
whereas the first event of their union is assessed separately by grid.py.
"""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

from grid import (ADDRESSES, AXES, BRANCHES, END, PANELS, RULES, START, TICKS,
                  TOL, centers, levels, line_table, predict, read_paths,
                  read_thresholds, regions, require)
import numpy as np


FIELDS = ("far", "early", "own", "early_remaining", "own_remaining")


def minimum_peak(waves, rows, cols, peaks, mask):
    """Keep every minimizing coordinate and every tied tick in the window."""
    value = float(peaks[mask].min())
    indices = np.flatnonzero(mask & (peaks == value))
    points = [[AXES[0][rows[r]], AXES[1][cols[r]], 520 + int(t)]
              for r in indices for t in np.flatnonzero(waves[r] == value)]
    require(len(points) >= len(indices) > 0, "missing minimizing point")
    return dict(value=value, points=points, count=len(indices), evaluated=int(mask.sum()),
                near_count=int(np.count_nonzero(mask & (peaks <= value+TOL))))


def maximum(a, b, mask, stop):
    """An exact maximum over [0,stop) with one witness on the requested mask."""
    # Each distinct row of the mask identifies a Cartesian product. At a fixed
    # tick the maxima of the two independent contributions can then be added.
    patterns, inverse = np.unique(mask, axis=0, return_inverse=True)
    best = None
    for k, pattern in enumerate(patterns):
        cols = np.flatnonzero(pattern)
        if not len(cols):
            continue
        rows = np.flatnonzero(inverse.ravel() == k)
        envelope = (a[rows, :stop].max(axis=0) + b[cols, :stop].max(axis=0)) / BRANCHES
        tick = int(envelope.argmax())
        i = rows[a[rows, tick].argmax()]
        j = cols[b[cols, tick].argmax()]
        value = float(envelope[tick])
        require(mask[i, j] and (a[i, tick]+b[j, tick])/BRANCHES == value, "bad maximum witness")
        # Prefer the earliest tick and then the smallest coordinates on a tie.
        candidate = (-value, tick, AXES[0][i], AXES[1][j])
        if best is None or candidate < best:
            best = candidate
    require(best is not None, "empty maximum region")
    neg, t, x, y = best
    return dict(value=-neg, point=[x, y, t], evaluated=int(mask.sum()))


def assess(root, key, center, masks):
    paths = read_paths(root / key / "paths.tsv")
    expected = [(addr, END-t) for addr, middle in zip(ADDRESSES, center)
                for t in (START[addr], middle, END)]
    require([(p.address, p.target_lag) for p in paths] == expected, f"{key}: path assignment")
    thresholds = read_thresholds(root / key / "threshold.tsv")
    a, b = [line_table(address, paths) for address in ADDRESSES]
    require(np.isfinite(a).all() and np.isfinite(b).all() and
            ((a.max(axis=0)+b.max(axis=0))/BRANCHES).max() < 1., "invalid potentials")
    x, y = center
    own = ((np.abs(np.asarray(AXES[0]) - x)[:, None] <= 20) &
           (np.abs(np.asarray(AXES[1]) - y)[None, :] <= 20))
    rows, cols = np.nonzero(own)
    remaining = masks["remaining"][rows, cols]
    require(len(rows) == 1681 and remaining.sum() == 1676, "own square")
    waves = (a[rows, 520:1021] + b[cols, 520:1021]) / BRANCHES
    peaks = waves.max(axis=1)
    weakest = minimum_peak(waves, rows, cols, peaks, np.ones(len(rows), dtype=bool))
    subset = minimum_peak(waves, rows, cols, peaks, remaining)
    far = maximum(a, b, masks["far"], TICKS)
    early = maximum(a, b, masks["positive"], 520)
    other_early = maximum(a, b, masks["remaining"], 520)
    require(weakest["value"] <= subset["value"] and early["value"] >= other_early["value"],
            "nested regions")

    # Re-evaluate one witness per bound with the full six-path equations.
    errors = []
    for item in (weakest, subset, far, early, other_early):
        u, w, t = item["points"][0] if "points" in item else item["point"]
        inputs = {addr: levels(addr, middle) for addr, middle in zip(ADDRESSES, (u, w))}
        trace, _ = predict(paths, inputs)
        errors.append(abs(float(trace[t]) - item["value"]))
    require(max(errors) < TOL, f"{key}: inconsistent witness")
    margins = []
    for rule, th in zip(RULES, thresholds.tolist()):
        row = dict(rule=rule, admitted=th < 1., threshold=th)
        if row["admitted"]:
            row.update(far=th-far["value"], early=th-early["value"],
                       own=weakest["value"]-th, early_remaining=th-other_early["value"],
                       own_remaining=subset["value"]-th)
        else:
            row.update(dict.fromkeys(FIELDS))
        margins.append(row)
    return dict(center=center, weakest=weakest, weakest_remaining=subset,
                strongest_far=far, strongest_early=early, strongest_early_remaining=other_early,
                max_witness_error=max(errors), margins=margins)


def work(task):
    root, panel = task
    targets = centers(panel)
    _, masks = regions(targets)
    models = {}
    for i, target in enumerate(targets):
        key = f"V20{PANELS[panel][0]+i:02d}"
        models[key] = assess(root, key, target, masks)
    groups = []
    for k, rule in enumerate(RULES):
        active = [m["margins"][k] for m in models.values() if m["margins"][k]["admitted"]]
        row = dict(rule=rule, admitted=len(active), refused=4-len(active))
        row.update({field: min((r[field] for r in active), default=None) for field in FIELDS})
        groups.append(row)
    return panel, models, groups


def main(root):
    report = dict(rules=RULES, tolerance=TOL, window=[520, 1020], models={}, groups={},
                  point_order=["a", "b", "tick"], fields=FIELDS,
                  interpretation="far,early: threshold minus maximum; own: minimum peak minus threshold")
    print("panel rule admitted", *FIELDS)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for panel, models, groups in pool.map(work, [(root, p) for p in PANELS]):
            report["models"].update(models)
            report["groups"][panel] = groups
            for row in groups:
                print(panel, row["rule"], row["admitted"],
                      *("-" if row[f] is None else f"{row[f]:.9g}" for f in FIELDS), flush=True)
    report["max_witness_error"] = max(m["max_witness_error"] for m in report["models"].values())
    with (root / "margin.json").open("x", encoding="utf-8") as dest:
        json.dump(report, dest, indent=2, allow_nan=False)
        dest.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
