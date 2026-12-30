"""U05.12 first responses at the original bounds, on the comparison server.

Run python3 tools/maps.py work/series12 after terminal.py. Use Recovery/maps.py
as prior_maps.py and Window/maps.py as window_maps.py. Each NPZ entry is
indexed by scenario, x-41, y-81. The shifted series use the same x,y domain,
paths and thresholds. Only the last input pulse on one line is delayed.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import lru_cache
import json
from pathlib import Path

import prior_maps as prior
import window_maps as window
from prior_maps import GAINS, IDS, OTHER, PANELS, SETS, SHAPE, SILENT, TOL, AXES, require
import audit
import grid
from equations import ADDRESSES, ALPHA, BRANCHES, TICKS, WIDTH, predict, tip_response
from stem import active
import numpy as np
from scipy.signal import lfilter


PREVIOUS = Path("../U05-11/work/series11")
MODES = ("A00", "N20", "M20")
VARIANTS = window.VARIANTS
REGULAR = ("source", "before", *(m+"_"+v for m in MODES for v in VARIANTS))
SHIFTED = tuple(f"{m}_shift{address}" for address in ADDRESSES for m in MODES)
SCENARIOS = REGULAR + SHIFTED
SIGNS = ((-20, -20), (-20, 20), (20, -20), (20, 20))


@lru_cache(maxsize=4)
def shifted_inputs(address, gain):
    # Keep both edges of the 20-tick pulse, then recompute the full active
    # segment from rest. Earlier activity can influence the last response.
    records = []
    for middle in grid.allowed(address):
        raw = bytearray(grid.levels(address, middle))
        require(raw[520:541] == bytes([1])*WIDTH + bytes(1), "last pulse")
        raw[520], raw[540] = 0, 1
        records.append(active(bytes(raw), gain))
    return records


@lru_cache(maxsize=12)
def shifted_tips(address, gain, contacts):
    return np.stack([tip_response(raw, contacts) for raw in shifted_inputs(address, gain)])


@lru_cache(maxsize=18)
def shifted_response(address, gain, contacts, length):
    wave = shifted_tips(address, gain, contacts)
    for _ in range(length):
        wave = lfilter([ALPHA], [1., ALPHA-1.], wave, axis=1)
    return wave


def shifted_table(address, paths, gain):
    total = np.zeros((len(grid.allowed(address)), TICKS))
    for p in paths:
        if p.address == address:
            response = shifted_response(address, gain, p.contacts, p.length)
            total[:, p.delay:] += response[:, :TICKS-p.delay]
    return total


def shifted_readout(paths, gain, i, address, threshold, observed):
    """Scan both lines jointly, then check complete time traces at selected cells."""
    drives, tables = {}, []
    for addr in ADDRESSES:
        inputs, table = ((shifted_inputs, shifted_table) if addr == address
                         else (grid.line_inputs, grid.line_table))
        drives[addr] = inputs(addr, GAINS[gain])
        tables.append(table(addr, paths, GAINS[gain]))
    a, b = tables
    # Only the calibrated threshold participates in this held-out test.
    first, near, sensitive, scanned = grid.first_maps(a, b, np.array([threshold, 1.]))
    ticks = first[0]
    centers = audit.centers(i)
    own = centers[i]
    corners = [(own[0]+dx, own[1]+dy) for dx, dy in SIGNS]
    measured = [int(ticks[x-41, y-81]) for x, y in corners]
    if threshold < 1.:
        require(measured == observed, f"target {i} shifted {address} {measured} vs {observed}")
    else:
        require(not observed or observed == [SILENT]*4, "shifted response despite K2 refusal")
    checks = {(x, y) for x in (41, 499) for y in (81, 499)}
    for x, y in centers.values():
        checks.update(((x, y), (y, x)))
        checks.update((x+dx, y+dy) for dx, dy in SIGNS)
    uncertain = {}
    if sensitive[0]:
        lo, hi = grid.first_maps(a, b, np.array([threshold-TOL, threshold+TOL]))[0]
        for r, c in zip(*np.nonzero(lo != hi), strict=True):
            point = int(r)+41, int(c)+81
            uncertain[point] = int(lo[r, c]), int(hi[r, c])
            checks.add(point)
        require(len(uncertain) == sensitive[0], "sensitivity count")

    error, differences, cells = 0., 0, []
    for x, y in sorted(checks):
        r, c = x-41, y-81
        full, _ = predict(paths, {12: drives[12][r], 73: drives[73][c]})
        joined = (a[r]+b[c])/BRANCHES
        error = max(error, float(np.max(np.abs(full-joined))))
        exact = int(ticks[r, c])
        require(exact == int(np.flatnonzero(joined >= threshold).min(initial=SILENT)),
                "shifted full scan differs from pruned scan")
        predicted = int(np.flatnonzero(full >= threshold).min(initial=SILENT))
        differences += int(predicted != exact)
        if (x, y) in uncertain:
            low, high = uncertain[x, y]
            require(low <= exact <= high and low <= predicted <= high and low < SILENT,
                    "shifted crossing beyond uncertainty interval")
            cells.append([x, y, low, exact, high, predicted, float(joined[low]-threshold)])
        else:
            require(exact == predicted, "shifted prediction mismatch")
    require(error <= TOL, "shifted potential error")
    return ticks, dict(gain=gain, threshold=threshold, admitted=threshold < 1.,
                       shifted_address=address, corners=measured, overlaps=4 if threshold < 1. else 0,
                       scanned_ticks=scanned, peak_within_tolerance=near[0],
                       ambiguous_first_tick=sensitive[0], sensitive_points=cells,
                       checked=len(checks), max_predict_error=error,
                       near_threshold_differences=differences)


def check_previous(key, entries, arrays, previous):
    """Check all U05.11 counterparts, including duplicate choices of the same shift."""
    with np.load(PREVIOUS/"grid.npz", allow_pickle=False) as archive:
        control = archive[key]
    require(control.shape == (len(window.SCENARIOS), *SHAPE), key+" archived grid")
    matches = {}
    for name in REGULAR:
        row = entries[name]
        if name in ("source", "before"):
            candidates = [name]
        else:
            suffix = name[3:]
            candidates = [m+suffix for m in window.MODES if previous[m+suffix]["extra"] == row["extra"]]
            require(candidates or row["extra"] > 0, key+" missing A00 reference")
        for code in candidates:
            ref = previous[code]
            require(all(ref[k] == row[k] for k in ("gain", "threshold", "admitted", "extra")) and
                    np.array_equal(arrays[name], control[window.SCENARIOS.index(code)]),
                    f"{key} {name} differs from U05.11 {code}")
        if candidates:
            matches[name] = candidates
    return matches


def compute(task):
    root, key, record, previous = task
    new, i = key[1:3], int(key[-2:])
    old = OTHER[new]
    source, target = f"W{old}{i:02d}", f"W{new}{i:02d}"
    require((record["old"], record["new"]) == (source, target), key+" direction")
    aliases = record["aliases"]
    require(set(aliases) == set(MODES), key+" modes")
    maps, entries, first_at, designs = {}, {}, {}, {}

    def alias(name, owner):
        maps[name] = maps[owner]
        entries[name] = dict(entries[owner], alias=owner, overlaps=0)

    def add(name, array, row, extra, trials=None, column=0):
        row["overlaps"] = prior.overlap(i, trials, column, array, row, key+" "+name) if trials else 0
        row["control"] = source if row["gain"] == old else target
        row["extra"] = extra
        maps[name], entries[name] = array, row

    for name, gain in (("source", old), ("before", new)):
        first, meta, _ = prior.readout(prior.PRIOR/source, gain, i, old_only=True)
        add(name, first[0], meta[0], None, record["before"] if name == "before" else None)

    target_paths = audit.check_paths(prior.PRIOR/target, i)
    for mode in MODES:
        owner = aliases[mode]
        extra = record[owner]["shift"] - record["new_shift"]
        require(0 <= extra <= int(mode[1:]) and first_at.setdefault(extra, mode) == owner,
                f"{key} {mode} shift or alias")
        require((root/key/mode).is_dir() == (mode == owner), f"{key} {mode} path folder")
        if mode != owner:
            for variant in VARIANTS:
                alias(mode+"_"+variant, owner+"_"+variant)
            continue
        for direction, gain, field in (("new", new, "trace"), ("back", old, "back")):
            first, meta, paths = prior.readout(root/key/mode, gain, i)
            require(paths == [p._replace(delay=p.delay+extra) for p in target_paths],
                    f"{key} {mode} path translation")
            require(meta[0]["threshold"] == entries["source"]["threshold"], key+" old K2")
            designs[mode] = paths
            for j, option in enumerate(("old", "k2")):
                name = mode+"_"+direction+"_"+option
                add(name, first[j], meta[j], extra, record[mode][field], j)
    matches = check_previous(key, entries, maps, previous)
    for address in ADDRESSES:
        variant = "shift"+str(address)
        for mode in MODES:
            owner = aliases[mode]
            name = mode+"_"+variant
            if owner != mode:
                alias(name, owner+"_"+variant)
                continue
            base = entries[mode+"_new_k2"]
            values, row = shifted_readout(designs[mode], new, i, address,
                                          base["threshold"], record[mode][variant])
            maps[name] = values
            entries[name] = dict(row, control=target, extra=base["extra"])
    require(tuple(maps) == SCENARIOS, key+" scenario order")
    return key, np.stack(list(maps.values())), dict(
        old=source, new=target, aliases=aliases, structures=len(first_at),
        matched_window=matches, scenarios=entries)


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
                    item["incomplete"] = int(item["admitted"] != 4)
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
                    item["individual"] = window.individual(baseline, ticks, earlier, entries,
                                                           f"{code} {panel} {name}")
                    item["vs_A00"] = prior.difference(reference, first, masks) if item["admitted"] else None
                    if name in SHIFTED:
                        regular = unions[mode+"_new_k2"]
                        item["vs_regular"] = prior.difference(regular, first, masks) if item["admitted"] else None
                    elif variant.startswith("new_"):
                        item["vs_before"] = prior.difference(unions["before"], first, masks) if item["admitted"] else None
            totals[code] = {label: {s: prior.aggregate([panels[p][s] for p in pack]) for s in SCENARIOS}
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
    require(AXES == (range(41, 500), range(81, 500)) and ADDRESSES == (12, 73)
            and SILENT == 1600 and WIDTH == 20 and len(PANELS) == 7, "grid profile")
    archived = json.loads((PREVIOUS/"grid.json").read_text())
    require(archived["ok"] and tuple(archived["scenarios"]) == window.SCENARIOS, "U05.11 order")
    terminal = json.loads((root/"terminal.json").read_text())
    require(terminal["ok"] and not terminal["partial"] and set(terminal["models"]) == set(IDS),
            "terminal coverage")
    arrays, models = {}, {}
    jobs = [(root, key, terminal["models"][key], archived["models"][key]["scenarios"]) for key in IDS]
    with ProcessPoolExecutor(max_workers=cfg.workers) as pool:
        for key, ticks, info in pool.map(compute, jobs):
            require(ticks.shape == (len(SCENARIOS), *SHAPE) and
                    (ticks >= 0).all() and (ticks <= SILENT).all(), key+" array")
            arrays[key], models[key] = ticks, info
            print(key, info["aliases"], flush=True)

    entries = [m["scenarios"][s] for m in models.values() for s in SCENARIOS]
    unique = [r for r in entries if "alias" not in r]
    overlaps = sum(r["overlaps"] for r in unique if "shifted_address" not in r)
    shifted = sum(r["overlaps"] for r in unique if "shifted_address" in r)
    structures = sum(m["structures"] for m in models.values())
    require(overlaps*8 == 7*terminal["first_checked"], "terminal non-shift records")
    require(structures == terminal["structures"] and len(unique) == len(IDS)*2 + 6*structures
            and shifted == 8*(structures-terminal["refused_k2"]), "distinct maps and shifted records")
    pairs = SHAPE[0]*SHAPE[1]
    stats = dict(ok=True, scenarios=SCENARIOS, pairs=pairs, transitions=len(models),
                 structures=structures, cells=len(entries)*pairs, unique_cells=len(unique)*pairs,
                 overlaps=overlaps, shift_overlaps=shifted, total_overlaps=overlaps+shifted,
                 matched_U05_11=sum(len(m["matched_window"]) for m in models.values()),
                 comparisons_U05_11=sum(len(v) for m in models.values() for v in m["matched_window"].values()),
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
    prior.save(files[2], dict(stats, sets=SETS, groups=groups, totals=totals,
                              notes=["Each group uses the first event across four neurons and the inclusive 520..1020 window.",
                                     "Source and back are compared with old W. Other controls use the unperturbed new W.",
                                     "Individual and vs_A00 compare each policy with A00 at the same stimulus and threshold rule.",
                                     "For shifted inputs vs_regular uses the same policy with both final onsets at 520.",
                                     "The 521-onset tests use the learned K2 and original grid without recalibration."]))
    for code in GAINS:
        for name, row in totals[code]["all"].items():
            print(code, name, row["admitted"], row["misses"], row["far"], row["intermediate"])
    print(stats)


if __name__ == "__main__":
    main()
