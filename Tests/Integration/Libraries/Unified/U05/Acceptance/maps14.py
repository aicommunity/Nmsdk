"""U05.14. First-spike maps after all acceptance decisions have been frozen.

On the comparison server, from U05-14, run with
PYTHONPATH=../U05-13/tools:../U05-12/tools python3 tools/maps14.py work/series14
The two old panels are checked against U05.13. No test map enters training.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

import maps13 as old
from maps13 import (ADDRESSES, ALPHA, AXES, BRANCHES, CORNERS, GAINS, OTHER, SHAPE,
                    SILENT, TICKS, TOL, WIDTH, crossing, grid, predict, prior,
                    read_paths, require, space, table)
import numpy as np
from scipy.signal import lfilter


PREVIOUS = Path("../U05-13/work/series13")
PANELS = {"P09": (9, (132, 363, 242, 458)), "P25": (25, (111, 269, 199, 471)),
          "P29": (29, (117, 338, 204, 465)), "P33": (33, (144, 402, 213, 306))}
SETS = {"old": ("P09", "P25"), "new": ("P29", "P33")}
ARMS = ("R", "AM", "AG", "DM", "DG", "JM", "JG")
PATTERNS = ("00", "30", "03", "21", "12", "back")
SCENARIOS = tuple(product(ARMS, PATTERNS))
IDS = tuple(f"T{code}{i:02d}" for code in GAINS for start, _ in PANELS.values()
            for i in range(start, start+4))
OLD_IDS = {key for key in IDS if int(key[-2:]) < 29}


def centers(i):
    for start, cycle in PANELS.values():
        if start <= i < start+4:
            return dict(enumerate(zip(cycle, cycle[1:]+cycle[:1]), start))
    raise ValueError(f"unknown U05.14 target {i}")


def read_case(folder):
    fixed = float((folder/"old.tsv").read_text(encoding="utf-8-sig"))
    require(0. < fixed < 1., f"{folder} return threshold")
    choices, by_design = {}, {}
    for arm, name, value in table(folder/"arms.tsv", "arm design threshold"):
        th = float(value)
        require(arm in ARMS and arm not in choices and 0. < th <= 1., f"{folder} arm {arm}")
        allowed = {"R00"} if arm == "R" else {"R00", arm[0]+"01", arm[0]+"02"}
        require(name in allowed, f"{folder} {arm} incompatible design {name}")
        paths = tuple(read_paths(folder/name/"paths.tsv"))
        require([p.address for p in paths] == [12]*3+[73]*3, f"{folder} addresses")
        require(by_design.setdefault(name, (paths, th)) == (paths, th),
                f"{folder} inconsistent calibration for {name}")
        choices[arm] = name, paths, th
    require(set(choices) == set(ARMS), f"{folder} missing choice")
    trials = {}
    for arm, pattern, corner, value in table(folder/"first.tsv", "arm pattern corner tick"):
        key, tick = (arm, pattern, corner), int(value)
        require(key not in trials and 0 <= tick <= SILENT, f"{folder} record {key}")
        trials[key] = tick
    require(set(trials) == set(product(ARMS, PATTERNS, CORNERS)), f"{folder} incomplete corners")
    return fixed, choices, trials


def drive(address, middle, delta, gain):
    if delta != 3:
        return old.drive(address, middle, delta, gain)
    raw = bytearray(grid.levels(address, middle))
    require(raw[520:540] == bytes([1])*WIDTH, "last pulse")
    raw[520:540] = bytes(WIDTH)
    raw[523:543] = bytes([1])*WIDTH
    return old.active(bytes(raw), gain)


@lru_cache(maxsize=16)
def inputs(address, delta, gain):
    if delta != 3:
        return old.inputs(address, delta, gain)
    return [drive(address, middle, delta, gain) for middle in grid.allowed(address)]


@lru_cache(maxsize=8)
def tips3(address, gain, contacts):
    return np.stack([old.tip_response(raw, contacts) for raw in inputs(address, 3, gain)])


@lru_cache(maxsize=16)
def wave3(address, gain, contacts, length):
    wave = tips3(address, gain, contacts)
    for _ in range(length):
        wave = lfilter([ALPHA], [1., ALPHA-1.], wave, axis=1)
    return wave


def line(paths, address, delta, gain):
    if delta != 3:
        return old.line(paths, address, delta, gain)
    out = np.zeros((len(grid.allowed(address)), TICKS))
    for p in paths:
        if p.address == address:
            wave = wave3(address, gain, p.contacts, p.length)
            out[:, p.delay:] += wave[:, :TICKS-p.delay]
    return out


def validate(a, b, paths, gain, delta, own, threshold, first, sensitive):
    """Reconstruct unpruned trajectories, including every numerically sensitive cell."""
    x, y = own
    checks = {(x+dx, y+dy) for dx, dy in CORNERS.values()}
    checks.update(((x, y), (y, x), (41, 81), (41, 499), (499, 81), (499, 499)))
    uncertain = {}
    if sensitive:
        lo, hi = grid.first_maps(a, b, np.array([threshold-TOL, threshold+TOL]))[0]
        for r, c in zip(*np.nonzero(lo != hi), strict=True):
            point = int(r)+41, int(c)+81
            uncertain[point] = int(lo[r, c]), int(hi[r, c])
            checks.add(point)
        require(len(uncertain) == sensitive, "sensitivity count")

    worst, differences, cells = 0., 0, []
    for u, v in sorted(checks):
        r, c = u-41, v-81
        full, _ = predict(paths, {addr: inputs(addr, d, gain)[pos]
                                  for addr, d, pos in zip(ADDRESSES, delta, (r, c), strict=True)})
        joined = (a[r]+b[c])/BRANCHES
        worst = max(worst, float(np.max(np.abs(full-joined))))
        exact, predicted = int(first[r, c]), crossing(full, threshold)
        require(exact == crossing(joined, threshold), "pruned scan differs from full scan")
        differences += int(predicted != exact)
        if (u, v) in uncertain:
            low, high = uncertain[u, v]
            require(low == crossing(joined, threshold-TOL) and
                    high == crossing(joined, threshold+TOL) and
                    low <= exact <= high and low <= predicted <= high and low < SILENT,
                    "crossing outside tolerance bounds")
            cells.append([u, v, low, exact, high, predicted, float(joined[low]-threshold)])
        else:
            require(exact == predicted, "first crossing mismatch")
    require(worst <= TOL, "potential reconstruction")
    i, j = x-41, y-81
    peaks = (a[i-20:i+21, None, 520:1021] + b[None, j-20:j+21, 520:1021]).max(axis=2)
    require(peaks.shape == (41, 41), "clipped own square")
    margin = peaks/BRANCHES - threshold
    dr, dc = np.unravel_index(margin.argmin(), margin.shape)
    corners = {name: dict(x=x+dx, y=y+dy, peak=float(peaks[20+dx, 20+dy]/BRANCHES),
                          margin=float(margin[20+dx, 20+dy]),
                          first=int(first[i+dx, j+dy]))
               for name, (dx, dy) in CORNERS.items()}
    return dict(checked=len(checks), max_predict_error=worst, corners=corners,
                near_threshold_differences=differences, ambiguous_first_tick=sensitive,
                sensitive_points=cells, own_min_margin=float(margin.min()),
                own_weakest=[x+int(dr)-20, y+int(dc)-20],
                own_below=int(np.count_nonzero(margin < 0)))


def compute(task):
    root, key, indices = task
    code, i = key[1:3], int(key[-2:])
    own = centers(i)[i]
    fixed, choices, trials = read_case(root/key)
    if key in OLD_IDS:
        with np.load(PREVIOUS/"grid13.npz", allow_pickle=False) as archive:
            original = archive[key]
        require(original.shape == (len(old.SCENARIOS), *SHAPE), key+" previous grid")
    data = np.empty((len(SCENARIOS), *SHAPE), dtype=np.int16)
    meta = {arm: {} for arm in ARMS}
    for pattern in PATTERNS:
        back = pattern == "back"
        gain = GAINS[OTHER[code] if back else code]
        delta = (0, 0) if back else tuple(map(int, pattern))
        # Share a scan only for identical physical paths, gain, input and threshold.
        designs = {}
        for arm in ARMS:
            name, paths, value = choices[arm]
            designs.setdefault(paths, {}).setdefault(fixed if back else value, []).append(arm)
        for paths, arms in designs.items():
            a, b = [line(paths, addr, d, gain) for addr, d in zip(ADDRESSES, delta, strict=True)]
            values = list(arms)
            for start in range(0, len(values), 2):
                block = values[start:start+2]
                th = np.array(block if len(block) == 2 else [block[0], 1.])
                ticks, near, sensitive, scanned = grid.first_maps(a, b, th)
                for j, threshold in enumerate(block):
                    first = ticks[j]
                    info = validate(a, b, paths, gain, delta, own, threshold, first, sensitive[j])
                    owners = arms[threshold]
                    for arm in owners:
                        name = choices[arm][0]
                        data[SCENARIOS.index((arm, pattern))] = first
                        meta[arm][pattern] = dict(info, design=name, step=int(name[1:]), gain=gain,
                                                  delta=delta, threshold=threshold, admitted=threshold < 1.,
                                                  owner=owners[0], peak_within_tolerance=near[j],
                                                  scanned_ticks=scanned)
                        for label, item in info["corners"].items():
                            require(item["first"] == trials[arm, pattern, label],
                                    f"{key} {arm} {pattern} {label} direct tick")
                        if key in OLD_IDS and arm == "R" and pattern in indices:
                            require(np.array_equal(first, original[indices[pattern]]),
                                    f"{key} R {pattern} differs from U05.13")
    require(all(set(m) == set(PATTERNS) for m in meta.values()), key+" map coverage")
    return key, data, meta


def group(arm, stacks, first, rows, masks):
    observed = first[arm]
    positive, far = masks["positive"], masks["far"]
    live = observed < SILENT
    early = positive & (observed < 520)
    late = positive & (observed > 1020) & live
    silent = positive & ~live
    false = far & live
    missed = early | late | silent
    complete = all(r["admitted"] for r in rows)
    item = dict(positive=int(positive.sum()), far_size=int(far.sum()),
                middle_size=int(masks["middle"].sum()), misses=int(missed.sum()),
                early=int(early.sum()), late=int(late.sum()), silent=int(silent.sum()),
                far=int(false.sum()), middle=int((masks["middle"] & live).sum()),
                centers=int((masks["centers"] & missed).sum()),
                corners=int((masks["corners"] & missed).sum()),
                remaining=int((masks["remaining"] & missed).sum()),
                refused=sum(not r["admitted"] for r in rows),
                passed=int(complete and not missed.any() and not false.any()),
                **prior.uncertainty(stacks[arm], rows, masks))
    require(item["misses"] == item["early"] + item["late"] + item["silent"]
            == item["centers"] + item["corners"] + item["remaining"], "miss partition")
    bases = {"R": "R"}
    if arm.endswith("G"):
        bases["M"] = arm[0]+"M"
    introduced = {}
    for label, base in bases.items():
        ref = first[base]
        diff = item["vs_"+label] = prior.difference(ref, observed, masks)
        introduced[base] = (missed & (ref >= 520) & (ref <= 1020)) | (false & (ref == SILENT))
        require(item["misses"] == diff["miss_introduced"] + diff["miss_both"]
                and item["far"] == diff["false_introduced"] + diff["false_both"]
                and int(positive[~prior.timely(ref)].sum()) == diff["miss_corrected"] + diff["miss_both"]
                and int(far[ref < SILENT].sum()) == diff["false_corrected"] + diff["false_both"]
                and int(introduced[base].sum()) == diff["miss_introduced"] + diff["false_introduced"],
                f"error partition {arm} vs {base}")
    return item, dict(early=early, late=late, silent=silent, far=false), introduced


def witnesses(root, ids, panel, arm, pattern, stacks, rows, errors, introduced):
    """Include new errors even when the first few failures are shared."""
    examples = []
    for kind, invalid in errors.items():
        points = {tuple(p) for p in np.argwhere(invalid)[:4]}
        for mask in introduced.values():
            points.update(tuple(p) for p in np.argwhere(invalid & mask)[:4])
        for r, c in sorted(points):
            x, y = int(r)+41, int(c)+81
            entry = dict(gain=ids[0][1:3], panel=panel, arm=arm, pattern=pattern, kind=kind,
                         x=x, y=y, first=int(stacks[arm][:, r, c].min()),
                         introduced_vs=[base for base, mask in introduced.items() if mask[r, c]],
                         reference_ticks={base: int(stacks[base][:, r, c].min()) for base in introduced})
            alternatives = []
            for key, times, row in zip(ids, stacks[arm], rows, strict=True):
                stimulus = {addr: drive(addr, middle, d, row["gain"])
                            for addr, middle, d in zip(ADDRESSES, (x, y), row["delta"], strict=True)}
                paths = read_paths(root/key/row["design"]/"paths.tsv")
                v, _ = predict(paths, stimulus)
                th, actual = row["threshold"], int(times[r, c])
                if actual != crossing(v, th):
                    require(any(u == x and w == y and full == crossing(v, th)
                                for u, w, _, _, _, full, _ in row["sensitive_points"]),
                            key+" example crossing")
                peak = int(v.argmax()) if kind == "far" else 520+int(v[520:1021].argmax())
                alternatives.append(dict(key=key, design=row["design"], threshold=th,
                                         neuron_tick=actual, peak_tick=peak,
                                         predicted_peak=float(v[peak]), margin=float(v[peak]-th)))
            witness = (max(alternatives, key=lambda a: a["margin"]) if kind == "silent"
                       else min(alternatives, key=lambda a: a["neuron_tick"]))
            examples.append(dict(entry, **witness))
    return examples


def collect(panels):
    return {arm: {pattern: prior.aggregate([p[arm][pattern] for p in panels])
                  for pattern in PATTERNS} for arm in ARMS}


def compare(root, models, arrays):
    groups, totals, examples = {}, {}, []
    sets = {kind: {} for kind in SETS}
    for code in GAINS:
        panels = groups[code] = {}
        for panel, (start, _) in PANELS.items():
            ids = [f"T{code}{i:02d}" for i in range(start, start+4)]
            _, masks = grid.regions(list(centers(start).values()))
            detail = panels[panel] = {arm: {} for arm in ARMS}
            for pattern in PATTERNS:
                stacks = {arm: np.stack([arrays[k][SCENARIOS.index((arm, pattern))] for k in ids])
                          for arm in ARMS}
                first = {arm: ticks.min(axis=0) for arm, ticks in stacks.items()}
                for arm in ARMS:
                    rows = [models[k][arm][pattern] for k in ids]
                    item, errors, added = group(arm, stacks, first, rows, masks)
                    detail[arm][pattern] = item
                    if item["misses"] or item["far"]:
                        examples.extend(witnesses(root, ids, panel, arm, pattern, stacks, rows, errors, added))
        totals[code] = collect(list(panels.values()))
        for kind, names in SETS.items():
            sets[kind][code] = collect([panels[name] for name in names])
        require(collect([sets[kind][code] for kind in SETS]) == totals[code], "stratum totals")
    return groups, totals, sets, examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=4)
    cfg = parser.parse_args()
    root = cfg.root
    archive, report = root/"grid14.npz", root/"maps14.json"
    space(root)
    require(not archive.exists() and not report.exists(), "choose clean map output paths")
    require(AXES == (range(41, 500), range(81, 500)) and ADDRESSES == (12, 73)
            and TICKS == SILENT == 1600 and WIDTH == 20 and len(set(IDS)) == 32, "grid profile")
    previous = json.loads((PREVIOUS/"maps13.json").read_text())
    require(previous["ok"] and OLD_IDS <= set(previous["models"])
            and previous["scenarios"] == list(map(list, old.SCENARIOS)), "U05.13 controls")
    indices = {pattern: previous["scenarios"].index(["R", pattern]) for pattern in ("00", "back")}
    models, arrays = {}, {}
    with ProcessPoolExecutor(max_workers=cfg.workers) as pool:
        for key, ticks, info in pool.map(compute, [(root, key, indices) for key in IDS]):
            space(root)
            require(ticks.shape == (len(SCENARIOS), *SHAPE) and
                    (ticks >= 0).all() and (ticks <= SILENT).all(), key+" array")
            arrays[key], models[key] = ticks, info
            print(key, "checked", flush=True)
    require(set(arrays) == set(IDS), "transition coverage")
    groups, totals, sets, examples = compare(root, models, arrays)
    unique = [model[arm][pattern] for model in models.values() for arm, pattern in SCENARIOS
              if model[arm][pattern]["owner"] == arm]
    pairs = SHAPE[0]*SHAPE[1]
    stats = dict(ok=True, pairs=pairs, transitions=len(models),
                 cells=len(models)*len(SCENARIOS)*pairs, unique_cells=len(unique)*pairs,
                 direct_matches=len(models)*len(SCENARIOS)*len(CORNERS),
                 matched_U05_13=len(OLD_IDS)*len(indices),
                 ambiguous_unique=sum(r["ambiguous_first_tick"] for r in unique),
                 full_checks=sum(r["checked"] for r in unique),
                 full_differences=sum(r["near_threshold_differences"] for r in unique),
                 max_predict_error=max(r["max_predict_error"] for r in unique))
    require(stats["direct_matches"] == 5376 and stats["matched_U05_13"] == 32, "overlap coverage")
    space(root)
    with archive.open("xb") as f:
        np.savez_compressed(f, **arrays)
    with np.load(archive, allow_pickle=False) as copy:
        require(set(copy.files) == set(IDS) and all(np.array_equal(copy[k], v) for k, v in arrays.items()),
                "map archive")
    prior.save(report, dict(stats, axes=[[a.start, a[-1]] for a in AXES], shape=SHAPE,
                            scenarios=SCENARIOS, silent=SILENT, tolerance=TOL,
                            panels=PANELS, partition=SETS, groups=groups, totals=totals, sets=sets,
                            models=models, examples=examples,
                            notes=["First event across four neurons, positive window 520..1020 inclusive.",
                                   "Old and new centers are reported separately in sets.",
                                   "Back uses the prior gain and threshold on selected paths.",
                                   "vs_M always refers to the same edit family as the G rule.",
                                   "Examples include up to four per error type and comparison.",
                                   "Direct matches count scenario entries, including shared recordings.",
                                   "Window peaks use no-feedback potentials. Only first crossing is modeled."]))
    for kind, strata in sets.items():
        for code, arms in strata.items():
            for arm, conditions in arms.items():
                for pattern, row in conditions.items():
                    print(kind, code, arm, pattern, row["misses"], row["far"], row["middle"], row["passed"])
    print(stats)


if __name__ == "__main__":
    main()
