"""Exhaustive U05.03 first-crossing maps on the comparison server.

From U05-03 use python3 tools/grid.py work/series03. For a separate, partial
check append --group A --panel old. The arrays in grid.npz are indexed by
model ID, rule, a-41 and b-81. Tick 1600 denotes silence or a refused model.
Admission is recorded separately in grid.json. No output feedback is modeled.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np

from equations import ADDRESSES, BRANCHES, TICKS, TOL, predict, read_paths
from sweep import END, SILENT, START, allowed, levels, line_table, read_thresholds, require, summarize


GROUPS = ("A", "H", "C10", "C20", "V10", "V20")
PANELS = {"old": (1, (120, 320, 220, 420, 120)),
          "fresh": (5, (145, 355, 235, 405, 145))}
AXES = tuple(allowed(a) for a in ADDRESSES)
SHAPE = tuple(map(len, AXES))
REFERENCE = Path("../U05-02/work/series02/sweep.json")


def centers(panel):
    cycle = PANELS[panel][1]
    return list(zip(cycle[:-1], cycle[1:]))


def distances(targets):
    a = np.asarray(AXES[0])[:, None]
    b = np.asarray(AXES[1])[None, :]
    both = np.full(SHAPE, TICKS)
    one = np.full(SHAPE, TICKS)
    for x, y in targets:
        da, db = np.abs(a-x), np.abs(b-y)
        d = np.maximum(da, db)
        np.minimum(both, d, out=both)
        # A single relocation needs one EXACT match to this particular center.
        # Nearest Chebyshev center alone would give a different stratification.
        np.minimum(one, d, where=(da == 0) ^ (db == 0), out=one)
    opened = set(targets) | {(y, x) for x, y in targets}
    require(len(opened) == 8 and (both == 0).sum() == 4, "ambiguous reference set")
    for x, y in opened:
        one[x-AXES[0].start, y-AXES[1].start] = TICKS
    require((one < TICKS).sum() == 4*sum(SHAPE)-16-len(opened), "single relocation grid")
    return both, one


def first_maps(a, b, thresholds):
    # At any fixed tick the two independently variable inputs can attain
    # their respective maxima simultaneously. The bound is exact on this grid.
    upper = (a.max(axis=0) + b.max(axis=0)) / BRANCHES
    require(np.isfinite(a).all() and np.isfinite(b).all() and upper.max() < 1., "invalid potentials")
    ticks = np.flatnonzero(upper >= min(thresholds) - TOL)
    first = np.full((2, *SHAPE), SILENT, dtype=np.int16)
    peak_near, tick_uncertain = [0, 0], [0, 0]
    if not ticks.size:
        return first, peak_near, tick_uncertain, 0
    # Bound the temporary float64 array to about 8 MiB per worker.
    left = np.ascontiguousarray(a[:, ticks])
    right = np.ascontiguousarray(b[:, ticks])
    step = max(1, min(16, 1_048_576 // (SHAPE[1] * len(ticks))))
    for start in range(0, SHAPE[0], step):
        block = slice(start, start+step)
        v = left[block, None, :] + right[None, :, :]
        v /= BRANCHES
        peaks = v.max(axis=2)
        for rule, th in enumerate(thresholds):
            if th == 1:
                continue
            active = peaks >= th
            idx = (v >= th).argmax(axis=2)
            first[rule, block] = np.where(active, ticks[idx], SILENT)
            peak_near[rule] += int(np.count_nonzero(np.abs(peaks-th) <= TOL))
            # Keep the exact >= decision. A perturbation bounded by TOL can
            # change the first tick if an earlier sample can reach threshold
            # or if the first supra-threshold sample can fall below it.
            earliest = (v >= th-TOL).argmax(axis=2)
            value = np.take_along_axis(v, idx[:, :, None], axis=2)[:, :, 0]
            ambiguous = np.where(active, (earliest != idx) | (value < th+TOL), peaks >= th-TOL)
            tick_uncertain[rule] += int(ambiguous.sum())
    require(np.all(first[1] >= first[0]), "earlier crossing after raising threshold")
    return first, peak_near, tick_uncertain, len(ticks)


def check_maps(paths, targets, own, a, b, thresholds, first):
    # Both simultaneous movements and the edges of the legal grid are present.
    x, y = own
    checks = [(i, j) for i in (AXES[0].start, AXES[0][-1]) for j in (AXES[1].start, AXES[1][-1])]
    checks += targets + [(j, i) for i, j in targets]
    checks += [(x+10, y-10), (x-20, y+20), (x+30, y+30), (x-60, y+60)]
    worst, differences = 0., 0
    for u, w in checks:
        require(u in AXES[0] and w in AXES[1], "invalid check point")
        i, j = u-AXES[0].start, w-AXES[1].start
        inputs = {addr: levels(addr, t) for addr, t in zip(ADDRESSES, (u, w))}
        native, _ = predict(paths, inputs)
        joined = (a[i] + b[j]) / BRANCHES
        err = float(np.max(np.abs(native-joined)))
        require(err < TOL, f"separable replay error {err}")
        worst = max(worst, err)
        for rule, th in enumerate(thresholds):
            exact = np.flatnonzero(joined >= th)
            tick = int(exact[0]) if exact.size else SILENT
            require(tick == first[rule, i, j], "pruned scan differs from full scan")
            other = np.flatnonzero(native >= th)
            reference = int(other[0]) if other.size else SILENT
            if tick != reference:
                require(abs(native[min(tick, reference)] - th) <= TOL, "prediction differs")
                differences += 1
    return dict(checked=len(checks), max_predict_error=worst, near_threshold_differences=differences)


def model_grid(root, key, targets, own):
    paths = read_paths(root / key / "paths.tsv")
    expected = [(addr, END-t) for addr, middle in zip(ADDRESSES, own)
                for t in (START[addr], middle, END)]
    require([(p.address, p.target_lag) for p in paths] == expected, f"{key}: path assignment")
    thresholds = read_thresholds(root / key / "threshold.tsv")
    a, b = [line_table(address, paths) for address in ADDRESSES]
    first, near, uncertain, n = first_maps(a, b, thresholds)
    meta = check_maps(paths, targets, own, a, b, thresholds, first)
    meta.update(thresholds=thresholds.tolist(), admitted=(thresholds < 1).tolist(),
                peak_within_tolerance=near, ambiguous_first_tick=uncertain, scanned_ticks=n)
    return first, meta


def counts(first, mask, available):
    rows = first[mask & available]
    out = dict(opportunities=int(mask.sum()), evaluated=len(rows))
    for field, event in (("hit", rows < TICKS), ("early", rows < 520),
                         ("inside", (520 <= rows) & (rows <= 1020)),
                         ("late", (rows > 1020) & (rows < TICKS)), ("silent", rows == SILENT)):
        out[field] = int(event.sum()) if len(rows) else None
    return out


def score(first, distance, radius, available):
    positive = counts(first, distance <= radius, available)
    far = counts(first, distance >= 3*radius, available)
    require(positive["opportunities"] == 4*(2*radius+1)**2, "positive area")
    positive["misses"] = positive["evaluated"] - positive["inside"] if available else None
    far["false_trials"] = far["hit"]
    gap = first.size - positive["opportunities"] - far["opportunities"]
    return dict(positive=positive, far=far, ignored=gap)


def group_grid(task):
    root, group, panel = task
    targets = centers(panel)
    distance, one = distances(targets)
    maps, models = {}, {}
    for offset, own in enumerate(targets):
        key = f"{group}{PANELS[panel][0]+offset:02d}"
        maps[key], models[key] = model_grid(root, key, targets, own)
    # The earliest event of any admitted model is the first event of their OR.
    # For refused models every grid entry equals SILENT. Track coverage separately.
    first = np.minimum.reduce(list(maps.values()))
    single = one < TICKS
    results = []
    for rule in (0, 1):
        n = sum(item["admitted"][rule] for item in models.values())
        summary = summarize(first[rule][single], one[single], n > 0)
        row = dict(admitted=n, refused=4-n, single=summary)
        for radius in (10, 20):
            row[str(radius)] = score(first[rule], distance, radius, n > 0)
        results.append(row)
    if panel == "old" and group in ("A", "H"):
        previous = json.loads(REFERENCE.read_text(encoding="utf-8"))
        for key, model in models.items():
            require(previous["admitted"][key] == model["admitted"], f"{key}: U05.02 admission")
        for rule, row in enumerate(results):
            ref = previous["groups"][group][rule]
            require(ref["combined"] == row["single"] and ref["admitted"] == row["admitted"],
                    f"{group} K{rule}: U05.02 single relocation mismatch")
            row["matched_U05_02"] = True
    return group, panel, results, maps, models


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--group", choices=GROUPS)
    parser.add_argument("--panel", choices=PANELS)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    args = parser.parse_args()
    require(SHAPE == (459, 419) and SILENT == 1600, "U05.03 grid profile")
    panels = [args.panel] if args.panel else PANELS
    groups = [args.group] if args.group else GROUPS
    tasks = [(args.root, g, p) for g in groups for p in panels]
    stem = "grid" + "".join("-"+s for s in (args.group, args.panel) if s)
    json_path, npz_path = [args.root / (stem + ext) for ext in (".json", ".npz")]
    require(not json_path.exists() and not npz_path.exists(), "choose fresh output paths")
    report = dict(axes=[[a.start, a[-1]] for a in AXES], silent=SILENT, tolerance=TOL,
                  first_crossing_only=True, shape=list(SHAPE), pairs=SHAPE[0]*SHAPE[1],
                  centers={p: centers(p) for p in panels}, models={}, groups={}, max_predict_error=0.)
    arrays = {}
    with ProcessPoolExecutor(max_workers=min(len(tasks), args.workers)) as executor:
        for group, panel, results, maps, models in executor.map(group_grid, tasks):
            arrays.update(maps)
            report["models"].update(models)
            report["groups"].setdefault(group, {})[panel] = results
            for rule, row in enumerate(results):
                stats = [(t, row[t]["positive"]["misses"], row[t]["far"]["false_trials"])
                         for t in ("10", "20")]
                print(group, panel, rule, row["admitted"], stats, row["single"]["all"]["hit"], flush=True)
    report["max_predict_error"] = max(m["max_predict_error"] for m in report["models"].values())
    with npz_path.open("xb") as dest:
        np.savez_compressed(dest, **arrays)
    with np.load(npz_path, allow_pickle=False) as saved:
        require(set(saved.files) == set(arrays) and
                all(np.array_equal(saved[k], v) for k, v in arrays.items()), "map archive")
    with json_path.open("x", encoding="utf-8") as dest:
        json.dump(report, dest, indent=2, allow_nan=False)
        dest.write("\n")


if __name__ == "__main__":
    main()
