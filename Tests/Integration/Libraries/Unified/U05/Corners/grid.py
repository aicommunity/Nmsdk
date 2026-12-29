"""Exhaustive U05.04 first-crossing maps on the comparison server.

From U05-04 use python3 tools/grid.py work/series04. For a separate, partial
check append --panel old. The arrays in grid.npz are indexed by
model ID, rule (K1=0, K2=1, K3=2), a-41 and b-81. Tick 1600 denotes silence or a refused model.
Admission is recorded separately in grid.json. No output feedback is modeled.
"""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"

import numpy as np

from equations import ADDRESSES, BRANCHES, TICKS, TOL, predict, read_paths
from sweep import END, SILENT, START, allowed, levels, line_table, require


PANELS = {"old": (1, (120, 320, 220, 420)),
          "fresh": (5, (145, 355, 235, 405)),
          "new01": (9, (130, 340, 245, 425)),
          "new02": (13, (168, 378, 268, 438)),
          "new03": (17, (115, 291, 193, 393)),
          "new04": (21, (156, 326, 211, 416))}
RULES = ("K1", "K2", "K3")
AXES = tuple(allowed(a) for a in ADDRESSES)
SHAPE = tuple(map(len, AXES))
REFERENCE = Path("../U05-03/work/series03/grid.npz")


def centers(panel):
    cycle = PANELS[panel][1]
    return list(zip(cycle, cycle[1:] + cycle[:1]))


def read_thresholds(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.reader(src, delimiter="\t"))
    require(len(rows) == 1 and len(rows[0]) == 9, f"{path}: expected three triples")
    items = np.array(rows[0], dtype=float).reshape((3, 3))
    require(np.isfinite(items).all(), f"{path}: nonfinite value")
    # Calibration is audited separately. A value of 1 denotes refusal.
    for lo, hi, th in items:
        require(th == 1. or (0. < th < 1. and lo < th < hi), f"{path}: threshold outside gap")
    return items[:, 2]


def regions(targets):
    a = np.asarray(AXES[0])[:, None]
    b = np.asarray(AXES[1])[None, :]
    distance = np.full(SHAPE, TICKS)
    corners = np.zeros(SHAPE, dtype=bool)
    for x, y in targets:
        da, db = np.abs(a-x), np.abs(b-y)
        np.minimum(distance, np.maximum(da, db), out=distance)
        corners |= (da == 20) & (db == 20)
    masks = dict(positive=distance <= 20, far=distance >= 60, centers=distance == 0,
                 corners=corners, remaining=(distance > 0) & (distance <= 20) & ~corners)
    require(masks["centers"].sum() == 4 and corners.sum() == 16 and
            masks["remaining"].sum() == 6704 and masks["positive"].sum() == 6724,
            "overlap or clipping in positive squares")
    return distance, masks


def first_maps(a, b, thresholds):
    # At any fixed tick the two independently variable inputs can attain
    # their respective maxima simultaneously. The bound is exact on this grid.
    upper = (a.max(axis=0) + b.max(axis=0)) / BRANCHES
    require(np.isfinite(a).all() and np.isfinite(b).all() and upper.max() < 1., "invalid potentials")
    ticks = np.flatnonzero(upper >= min(thresholds) - TOL)
    first = np.full((len(RULES), *SHAPE), SILENT, dtype=np.int16)
    peak_near, tick_uncertain = [0] * len(RULES), [0] * len(RULES)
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
    # K2 can lower the threshold. Only compare maps in actual threshold order.
    order = np.argsort(thresholds)
    for old, new in zip(order, order[1:]):
        require(np.all(first[new] >= first[old]), "earlier crossing after raising threshold")
    return first, peak_near, tick_uncertain, len(ticks)


def check_maps(paths, targets, own, a, b, thresholds, first):
    # Both simultaneous movements and the edges of the legal grid are present.
    x, y = own
    checks = [(i, j) for i in (AXES[0].start, AXES[0][-1]) for j in (AXES[1].start, AXES[1][-1])]
    checks += targets + [(j, i) for i, j in targets]
    checks += [(u+dx, w+dy) for u, w in targets for dx in (-20, 20) for dy in (-20, 20)]
    checks += [(x+10, y-10), (x-19, y+20), (x+30, y+30), (x-60, y+60)]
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


def group_grid(task):
    root, panel = task
    targets = centers(panel)
    distance, masks = regions(targets)
    maps, models = {}, {}
    for offset, own in enumerate(targets):
        key = f"V20{PANELS[panel][0]+offset:02d}"
        maps[key], models[key] = model_grid(root, key, targets, own)
    if panel in ("old", "fresh"):
        # In U05.03, K1 followed K0. U05.04 starts with K1.
        with np.load(REFERENCE, allow_pickle=False) as prior:
            for key, first in maps.items():
                require(np.array_equal(first[0], prior[key][1]), f"{key}: U05.03 K1 mismatch")
                models[key]["matched_U05_03"] = True
    # The first event of their OR is the earliest across admitted models.
    # A refused model contributes SILENT everywhere and has no trial coverage.
    first = np.minimum.reduce(list(maps.values()))
    results = []
    for k, rule in enumerate(RULES):
        n = sum(item["admitted"][k] for item in models.values())
        row = dict(rule=rule, admitted=n, refused=4-n,
                   ignored=int(((distance > 20) & (distance < 60)).sum()))
        for label, mask in masks.items():
            entry = counts(first[k], mask, n > 0)
            if label == "far":
                entry["false_trials"] = entry["hit"]
            else:
                entry["misses"] = entry["evaluated"] - entry["inside"] if n else None
            row[label] = entry
        if n:
            require(row["positive"]["misses"] ==
                    sum(row[c]["misses"] for c in ("centers", "corners", "remaining")),
                    "positive partition mismatch")
        results.append(row)
    return panel, results, maps, models


def write_errors(writer, panel, results, maps):
    # i and j are zero-based. t1..t4 follow the four consecutive IDs on this panel.
    distance, masks = regions(centers(panel))
    first = np.minimum.reduce(list(maps.values()))
    for k, row in enumerate(results):
        if not row["admitted"]:
            continue
        miss = masks["positive"] & ((first[k] < 520) | (first[k] > 1020))
        false = masks["far"] & (first[k] < TICKS)
        require(miss.sum() == row["positive"]["misses"] and false.sum() == row["far"]["false_trials"],
                "error table coverage")
        for i, j in zip(*np.nonzero(miss | false)):
            if false[i, j]:
                kind = "far"
            else:
                kind = next(c for c in ("centers", "corners", "remaining") if masks[c][i, j])
            writer.writerow([panel, row["rule"], kind, AXES[0][i], AXES[1][j], distance[i, j],
                             i, j, first[k, i, j], *(v[k, i, j] for v in maps.values())])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--panel", choices=PANELS)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    args = parser.parse_args()
    require(SHAPE == (459, 419) and SILENT == 1600, "U05.04 grid profile")
    panels = [args.panel] if args.panel else PANELS
    tasks = [(args.root, p) for p in panels]
    stem = "grid-" + args.panel if args.panel else "grid"
    files = [args.root / (stem + ext) for ext in (".json", ".npz", "-errors.tsv")]
    json_path, npz_path, errors_path = files
    require(not any(f.exists() for f in files), "choose fresh output paths")
    report = dict(axes=[[a.start, a[-1]] for a in AXES], silent=SILENT, tolerance=TOL,
                  first_crossing_only=True, shape=list(SHAPE), pairs=SHAPE[0]*SHAPE[1],
                  rules=RULES, centers={p: centers(p) for p in panels}, models={}, groups={},
                  ids={}, errors=errors_path.name, max_predict_error=0.)
    arrays = {}
    with ProcessPoolExecutor(max_workers=min(len(tasks), args.workers)) as executor:
        for panel, results, maps, models in executor.map(group_grid, tasks):
            arrays.update(maps)
            report["models"].update(models)
            report["groups"][panel] = results
            report["ids"][panel] = list(maps)
            for row in results:
                print(panel, row["rule"], row["admitted"], row["positive"]["misses"],
                      row["centers"]["misses"], row["corners"]["misses"], row["remaining"]["misses"],
                      row["far"]["false_trials"], flush=True)
    with errors_path.open("x", encoding="utf-8", newline="") as dest:
        writer = csv.writer(dest, delimiter="\t", lineterminator="\n")
        writer.writerow("panel rule kind a b d i j first t1 t2 t3 t4".split())
        for panel, results in report["groups"].items():
            write_errors(writer, panel, results, {k: arrays[k] for k in report["ids"][panel]})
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
