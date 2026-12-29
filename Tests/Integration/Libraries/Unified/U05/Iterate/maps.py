"""U05.06 first events, frozen U05.05 controls and matched R/I/P comparisons.

On the comparison server run python3 tools/maps.py work/series06.
The numerical maps stop at the first event, including for private stems.
"""
from settings import configure

configure()
import grid

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import combinations
import json
from pathlib import Path
import numpy as np


PRIOR = Path("../U05-05/work/series05/grid.npz")
CONTROLS = ("D", "R12", "R16")
SCHEMES = (*CONTROLS, "I12", "I16", "P12", "P16")
PANEL_NAMES = ("old", "new01", "new02")


def compute(task):
    root, scheme, panel = task
    # Stem/grid.py binds its labels 'old' and 'mixed' to U05.04. Always use
    # a distinct private label in this worker, even for this series' 'old'.
    # All other code, including the output, uses the U05.06 panel names.
    alias = "series06_" + panel
    original = grid.PANELS
    grid.PANELS = {alias: original[panel]}
    try:
        _, _, rows, maps, models, conflicts = grid.group_grid((root, scheme, alias))
    finally:
        grid.PANELS = original
    if panel == "old" and scheme in CONTROLS:
        with np.load(PRIOR, allow_pickle=False) as previous:
            for n in range(1, 5):
                key, reference = f"{scheme}{n:02d}", f"{scheme}{n+8:02d}"
                grid.require(np.array_equal(maps[key], previous[reference]),
                             f"U05.05 first-event maps differ: {key}, {reference}")
                models[key]["matched_U05_05"] = reference
    return scheme, panel, rows, maps, models, conflicts


def bounds(v):
    return [int(v.min()), int(v.max())] if v.size else None


def describe_errors(keys, ticks, mask, targets, distance):
    i, j = np.nonzero(mask)
    a, b = i+grid.AXES[0].start, j+grid.AXES[1].start
    times = ticks[:, i, j]
    first = times.min(axis=0)
    earliest = (times == first) & (first < grid.SILENT)
    # The nearest center and the neuron actually responding need not coincide.
    # Count ties for every involved neuron and keep all four ticks per example.
    nearest = np.stack([np.maximum(abs(a-x), abs(b-y)) == distance[i, j] for x, y in targets])
    examples = []
    for r in range(min(5, len(i))):
        examples.append(dict(a=int(a[r]), b=int(b[r]), d=int(distance[i[r], j[r]]),
                             first=int(first[r]), ticks=times[:, r].tolist(),
                             nearest=[keys[q] for q in np.flatnonzero(nearest[:, r])],
                             responding_first=[keys[q] for q in np.flatnonzero(earliest[:, r])]))
    return dict(count=len(i), a=bounds(a), b=bounds(b), d=bounds(distance[i, j]),
                silent=int((first == grid.SILENT).sum()),
                nearest=dict(zip(keys, nearest.sum(axis=1).tolist())),
                responding_first=dict(zip(keys, earliest.sum(axis=1).tolist())),
                examples=examples)


def errors(panel, keys, ticks, rows):
    targets = grid.centers(panel)
    distance, masks = grid.regions(targets)
    combined = ticks.min(axis=0)
    results = []
    for k, row in enumerate(rows):
        entry = dict(rule=row["rule"], admitted=row["admitted"], ids=keys, miss=None, far=None)
        if row["admitted"]:
            first = combined[k]
            miss = masks["positive"] & ((first < 520) | (first > 1020))
            far = masks["far"] & (first < grid.SILENT)
            entry["miss"] = describe_errors(keys, ticks[:, k], miss, targets, distance)
            entry["far"] = describe_errors(keys, ticks[:, k], far, targets, distance)
            grid.require(entry["miss"]["count"] == row["positive"]["misses"] and
                         entry["far"]["count"] == row["far"]["false_trials"], "error log coverage")
        results.append(entry)
    return results


def difference(left, right):
    unequal = left != right
    both = (left < grid.SILENT) & (right < grid.SILENT)
    timing = unequal & both
    i, j = np.nonzero(unequal)
    return dict(same_ticks=not len(i), different=len(i), pairs=left.size,
                only_left=int(((left < grid.SILENT) & (right == grid.SILENT)).sum()),
                only_right=int(((right < grid.SILENT) & (left == grid.SILENT)).sum()),
                timing_only=int(timing.sum()),
                max_tick_difference=int(np.max(np.abs(left[timing]-right[timing]), initial=0)),
                examples=[[grid.AXES[0][u], grid.AXES[1][v], int(left[u, v]), int(right[u, v])]
                          for u, v in zip(i[:5], j[:5])])


def compare(panel, report, arrays):
    results = {}
    for suffix in ("12", "16"):
        for lhs, rhs in combinations(("R"+suffix, "I"+suffix, "P"+suffix), 2):
            left, right = (report["ids"][scheme][panel] for scheme in (lhs, rhs))
            rows = results[lhs+"-"+rhs] = []
            for k, rule in enumerate(grid.RULES):
                models = {}
                for a, b in zip(left, right, strict=True):
                    delta = difference(arrays[a][k], arrays[b][k])
                    delta["admitted"] = [report["models"][key]["admitted"][k] for key in (a, b)]
                    models[a+"-"+b] = delta
                first = [np.minimum.reduce([arrays[key][k] for key in keys]) for keys in (left, right)]
                rows.append(dict(rule=rule, combined=difference(*first), models=models,
                                 same_admission=all(v["admitted"][0] == v["admitted"][1]
                                                    for v in models.values()),
                                 different_model_cells=sum(v["different"] for v in models.values())))
    return results


def save(path, data):
    with path.open("x", encoding="utf-8") as dest:
        json.dump(data, dest, indent=2, allow_nan=False)
        dest.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    args = parser.parse_args()
    root = args.root
    grid.require(set(grid.PANELS) == set(PANEL_NAMES) and set(grid.GAINS) == set(SCHEMES),
                 "expected U05.06 settings")
    outputs = [root / name for name in ("grid.json", "grid.npz", "grid-errors.tsv", "maps.json")]
    grid.require(not any(p.exists() for p in outputs), "choose a clean output directory")
    report = dict(axes=[[a.start, a[-1]] for a in grid.AXES], silent=grid.SILENT,
                  tolerance=grid.TOL, first_crossing_only=True, shape=list(grid.SHAPE),
                  pairs=int(np.prod(grid.SHAPE)), rules=grid.RULES, models={}, groups={}, ids={},
                  centers={p: grid.centers(p) for p in PANEL_NAMES},
                  conflicts={}, errors=outputs[2].name)
    arrays = {}
    tasks = [(root, s, p) for s in SCHEMES for p in PANEL_NAMES]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for scheme, panel, rows, maps, models, conflicts in pool.map(compute, tasks):
            arrays.update(maps)
            report["models"].update(models)
            report["groups"].setdefault(scheme, {})[panel] = rows
            report["ids"].setdefault(scheme, {})[panel] = list(maps)
            report["conflicts"].setdefault(scheme, {})[panel] = conflicts
            print(scheme, panel, [(r["admitted"], r["positive"]["misses"], r["far"]["false_trials"])
                                  for r in rows], flush=True)
    grid.require(len(arrays) == 84, "incomplete U05.06 grid")
    report["max_predict_error"] = max(m["max_predict_error"] for m in report["models"].values())
    matched = {key: m["matched_U05_05"] for key, m in report["models"].items() if "matched_U05_05" in m}
    grid.require(len(matched) == 12, "incomplete U05.05 replay")
    summary = dict(rules=grid.RULES, silent=grid.SILENT, first_crossing_only=True,
                   matched_U05_05=matched, errors={}, comparisons={},
                   comparison_example_fields=["a", "b", "first_left", "first_right"])
    with outputs[2].open("x", encoding="utf-8", newline="") as dest:
        writer = csv.writer(dest, delimiter="\t", lineterminator="\n")
        writer.writerow("scheme panel rule kind a b d i j first t1 t2 t3 t4".split())
        for scheme, panel_rows in report["groups"].items():
            for panel, rows in panel_rows.items():
                keys = report["ids"][scheme][panel]
                maps = {key: arrays[key] for key in keys}
                grid.write_errors(writer, scheme, panel, rows, maps)
                item = errors(panel, keys, np.stack(list(maps.values())), rows)
                summary["errors"].setdefault(scheme, {})[panel] = item
    for panel in PANEL_NAMES:
        pairs = summary["comparisons"][panel] = compare(panel, report, arrays)
        for name, rows in pairs.items():
            print(panel, name, [(r["different_model_cells"], r["combined"]["different"]) for r in rows])
    with outputs[1].open("xb") as dest:
        np.savez_compressed(dest, **arrays)
    with np.load(outputs[1], allow_pickle=False) as saved:
        grid.require(set(saved.files) == set(arrays) and
                     all(np.array_equal(saved[k], v) for k, v in arrays.items()), "map archive")
    save(outputs[0], report)
    save(outputs[3], summary)


if __name__ == "__main__":
    main()
