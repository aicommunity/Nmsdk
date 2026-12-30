"""First events and timing margins for U05.11. Run on the comparison server.

python3 tools/maps.py work/series11
Use the unmodified Recovery/maps.py as tools/prior_maps.py. Its scanner
reconstructs currents from the actual path and threshold files. Uniform
translation is tested only after scanning, never used to generate a map.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path

import prior_maps as prior
from prior_maps import GAINS, IDS, OTHER, PANELS, SETS, SHAPE, SILENT, TOL, AXES, require
import audit
import grid
import numpy as np


RECOVERY = Path("../U05-10/work/series10")
MODES = ("A00", "E01", "T01", "E20", "T20")
VARIANTS = ("new_old", "new_k2", "back_old", "back_k2")
SCENARIOS = ("source", "before", *(m+"_"+v for m in MODES for v in VARIANTS))
OFFSETS = (-1, 0, 1)


def compute(task):
    root, key, record = task
    new, i = key[1:3], int(key[-2:])
    old = OTHER[new]
    source, target = f"W{old}{i:02d}", f"W{new}{i:02d}"
    require((record["old"], record["new"]) == (source, target), key+" direction")
    aliases = record["aliases"]
    require(set(aliases) == set(MODES), key+" modes")
    maps, entries, matched = {}, {}, {}
    with np.load(RECOVERY/"grid.npz", allow_pickle=False) as archive:
        control = archive[key]
    require(control.shape == (len(prior.SCENARIOS), *SHAPE), key+" archived grid")

    def add(name, array, row, extra, reference, trials=None, column=0):
        row["overlaps"] = prior.overlap(i, trials, column, array, row, key+" "+name) if trials else 0
        row["control"] = source if row["gain"] == old else target
        row["extra"] = extra
        if reference:
            require(np.array_equal(array, control[prior.SCENARIOS.index(reference)]),
                    f"{key} {name} differs from U05.10 {reference}")
            matched[name] = reference
        maps[name], entries[name] = array, row

    for name, gain in (("source", old), ("before", new)):
        first, meta, _ = prior.readout(prior.PRIOR/source, gain, i, old_only=True)
        add(name, first[0], meta[0], None, name, record["before"] if name == "before" else None)

    target_paths = audit.check_paths(prior.PRIOR/target, i)
    target_th = grid.read_thresholds(prior.PRIOR/target/"threshold.tsv")[1]
    first_at = {}
    for mode in MODES:
        owner = aliases[mode]
        extra = record[owner]["shift"] - record["new_shift"]
        require(0 <= extra <= int(mode[1:]) and first_at.setdefault(extra, mode) == owner,
                f"{key} {mode} shift or alias")
        require((root/key/mode).is_dir() == (mode == owner), f"{key} {mode} path folder")
        if mode != owner:
            for variant in VARIANTS:
                alias = owner+"_"+variant
                maps[mode+"_"+variant] = maps[alias]
                entries[mode+"_"+variant] = dict(entries[alias], alias=alias, overlaps=0)
            continue
        check = "P" if extra == 0 else (
            "C" if record["old_shift"] == record["new_shift"] + extra else None)
        for direction, gain, field in (("new", new, "trace"), ("back", old, "back")):
            first, meta, paths = prior.readout(root/key/mode, gain, i)
            require(paths == [p._replace(delay=p.delay+extra) for p in target_paths],
                    f"{key} {mode} path translation")
            require(meta[0]["threshold"] == entries["source"]["threshold"], key+" old K2")
            if not extra:
                require(meta[1]["threshold"] == target_th and target_th < 1., key+" A00 K2")
            for j, option in enumerate(("old", "k2")):
                suffix = "_"+direction+"_"+option
                add(mode+suffix, first[j], meta[j], extra, check+suffix if check else None,
                    record[mode][field], j)
    require(tuple(maps) == SCENARIOS, key+" scenario order")
    return key, np.stack(list(maps.values())), dict(
        old=source, new=target, aliases=aliases, structures=len(first_at),
        matched_recovery=matched, scenarios=entries)


def individual(baseline, ticks, earlier, rows, label):
    """All grid cells, one count per responding neuron. Silence is never shifted."""
    same = np.array([a["threshold"] == b["threshold"] for a, b in zip(earlier, rows, strict=True)])
    live = np.array([a["admitted"] and b["admitted"] for a, b in zip(earlier, rows, strict=True)])
    extra = np.array([r["extra"] for r in rows])[:, None, None]
    expected = np.minimum(SILENT, baseline + extra)
    comparable = (same & live)[:, None, None]
    require(not np.any(comparable & (ticks != expected)), label+" equal-threshold translation")
    a, b = baseline < SILENT, ticks < SILENT
    active = live[:, None, None]
    both = active & a & b
    difference = ticks - baseline
    return dict(comparable_models=int(live.sum()), same_threshold=int((same & live).sum()),
                longer_models=int((active & (extra > 0)).sum()),
                responses=int(both.sum()), delayed=int((both & (difference > 0)).sum()),
                delayed_gt1=int((both & (difference > 1)).sum()),
                advanced=int((both & (difference < 0)).sum()),
                gained=int((active & ~a & b).sum()), lost=int((active & a & ~b).sum()),
                predicted_clipping=int((comparable & a & (expected == SILENT)).sum()),
                translation_mismatches=int((active & (ticks != expected)).sum()))


def limits(ticks):
    moving = ticks[ticks < SILENT]
    if not moving.size:
        return dict(first=None, last=None, left_margin=None, right_margin=None)
    first, last = int(moving.min()), int(moving.max())
    return dict(first=first, last=last, left_margin=first-520, right_margin=1020-last)


def window(first, baseline, masks):
    """Move one edge only. The original K2 and all measured times stay fixed."""
    ref = baseline[masks["positive"]]
    require(prior.timely(ref).all(), "A00 positive reference")
    start, stop = int(ref.min()), int(ref.max())
    positive = first[masks["positive"]]
    return dict(positive=limits(positive), centers=limits(first[masks["centers"]]),
                left_edges=[start+d for d in OFFSETS], right_edges=[stop+d for d in OFFSETS],
                left_misses=[int(((positive < start+d) | (positive > 1020)).sum()) for d in OFFSETS],
                right_misses=[int(((positive < 520) | (positive > stop+d)).sum()) for d in OFFSETS])


def summarize(rows):
    # Absolute times and margins are never additive. Deadline counts refer
    # to the same offset from each panel's own A00 boundary.
    out = prior.aggregate([{k: v for k, v in row.items() if k != "window"} for row in rows])
    if "window" not in rows[0]:
        return out
    windows = [row["window"] for row in rows]
    w = out["window"] = {}
    for part in ("positive", "centers"):
        bounds = w[part] = {}
        for field in ("first", "last", "left_margin", "right_margin"):
            values = [r[part][field] for r in windows if r[part][field] is not None]
            bounds[field] = (max if field == "last" else min)(values, default=None)
    for field in ("left_misses", "right_misses"):
        w[field] = [sum(r[field][j] for r in windows) for j in range(len(OFFSETS))]
    return out


def compare(models, arrays, writer):
    groups, totals = {}, {}
    with np.load(prior.PRIOR/"grid.npz", allow_pickle=False) as archive:
        for code in GAINS:
            panels = groups[code] = {}
            for panel, (start, _) in PANELS.items():
                ids = [f"T{code}{i:02d}" for i in range(start, start+4)]
                dist, masks = grid.regions(grid.centers(panel))
                references = {field: np.stack([archive[models[k][field]][1] for k in ids])
                              for field in ("old", "new")}
                rows = panels[panel] = {}
                unions, originals = {}, {}
                for index, name in enumerate(SCENARIOS):
                    entries = [models[k]["scenarios"][name] for k in ids]
                    field = "old" if name == "source" or "_back_" in name else "new"
                    require(all(entry["control"] == models[k][field]
                                for k, entry in zip(ids, entries, strict=True)), name+" reference")
                    ticks = np.stack([arrays[k][index] for k in ids])
                    first, item = prior.group(ticks, entries, references[field], masks, name)
                    unions[name], rows[name] = first, item
                    if name in ("source", "A00_new_k2"):
                        require(item["passed"] and item["different_model_cells"] == 0,
                                f"{code} {panel} {name} differs from U05.09")
                    prior.write_errors(writer, code, panel, name, ticks, first, dist, masks, item)
                    if name in ("source", "before"):
                        continue
                    mode, variant = name.split("_", 1)
                    if mode == "A00":
                        originals[variant] = ticks, entries
                    baseline, earlier = originals[variant]
                    reference = unions["A00_"+variant]
                    item["individual"] = individual(baseline, ticks, earlier, entries,
                                                    f"{code} {panel} {name}")
                    item["vs_A00"] = prior.difference(reference, first, masks) if item["admitted"] else None
                    if variant.startswith("new_"):
                        item["vs_before"] = prior.difference(unions["before"], first, masks) if item["admitted"] else None
                    if variant == "new_k2":
                        item["window"] = window(first, reference, masks)
            totals[code] = {label: {s: summarize([panels[p][s] for p in pack]) for s in SCENARIOS}
                            for label, pack in SETS.items()}
    return groups, totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    cfg = parser.parse_args()
    root = cfg.root
    files = [root/name for name in ("grid.npz", "grid.json", "maps.json", "grid-errors.tsv")]
    require(not any(p.exists() for p in files), "choose clean map output paths")
    require(SHAPE == (459, 419) and SILENT == 1600 and len(PANELS) == 7, "grid profile")
    archived = json.loads((RECOVERY/"grid.json").read_text())
    require(archived["ok"] and tuple(archived["scenarios"]) == prior.SCENARIOS, "U05.10 order")
    terminal = json.loads((root/"terminal.json").read_text())
    require(terminal["ok"] and not terminal["partial"] and set(terminal["models"]) == set(IDS),
            "terminal coverage")
    arrays, models = {}, {}
    jobs = [(root, key, terminal["models"][key]) for key in IDS]
    with ProcessPoolExecutor(max_workers=cfg.workers) as pool:
        for key, ticks, info in pool.map(compute, jobs):
            require(ticks.shape == (len(SCENARIOS), *SHAPE) and
                    (ticks >= 0).all() and (ticks <= SILENT).all(), key+" array")
            arrays[key], models[key] = ticks, info
            print(key, info["aliases"], flush=True)

    entries = [m["scenarios"][s] for m in models.values() for s in SCENARIOS]
    unique = [r for r in entries if "alias" not in r]
    overlaps = sum(r["overlaps"] for r in unique)
    require(overlaps*8 == 7*terminal["first_checked"], "terminal non-shift records")
    structures = sum(m["structures"] for m in models.values())
    require(structures == terminal["structures"] and len(unique) == len(IDS)*2 + 4*structures,
            "distinct maps")
    pairs = SHAPE[0]*SHAPE[1]
    stats = dict(ok=True, scenarios=SCENARIOS, pairs=pairs, transitions=len(models),
                 structures=structures, cells=len(entries)*pairs, unique_cells=len(unique)*pairs,
                 overlaps=overlaps, matched_U05_10=sum(len(m["matched_recovery"]) for m in models.values()),
                 ambiguous_unique=sum(r["ambiguous_first_tick"] for r in unique),
                 max_predict_error=max(r["max_predict_error"] for r in unique))
    with files[3].open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow("final_gain panel scenario kind x y distance first t1 t2 t3 t4".split())
        groups, totals = compare(models, arrays, writer)
    with files[0].open("xb") as f:
        np.savez_compressed(f, **arrays)
    with np.load(files[0], allow_pickle=False) as copy:
        require(set(copy.files) == set(IDS) and all(np.array_equal(copy[k], v) for k, v in arrays.items()),
                "map archive")
    prior.save(files[1], dict(stats, axes=[[a.start, a[-1]] for a in AXES], shape=SHAPE,
                              silent=SILENT, tolerance=TOL, first_crossing_only=True, models=models))
    prior.save(files[2], dict(stats, sets=SETS, groups=groups, totals=totals, offsets=OFFSETS,
                              notes=["Source and back are compared with old W, other cases with new W.",
                                     "Individual counts compare admitted neurons with A00 at the same gain and threshold rule.",
                                     "Group counts refer to the first response of the four neurons.",
                                     "Window limits describe non-silent positive responses. Inspect misses and refusals separately.",
                                     "Each diagnostic changes one bound at the A00 panel extremum plus the indicated offset.",
                                     "Total diagnostic misses use panel-specific bounds. Margins use the original 520..1020 window."]))
    for code in GAINS:
        for name, row in totals[code]["all"].items():
            print(code, name, row["admitted"], row["misses"], row["far"], row["intermediate"],
                  row.get("individual", {}).get("delayed"), row.get("window", ""))
    print(stats)


if __name__ == "__main__":
    main()
