"""U05.15. Compare first responses after the five decisions have been frozen.

From U05-15 on the comparison server:
PYTHONPATH=tools:../U05-14/tools:../U05-13/tools:../U05-12/tools \
    python3 tools/maps15.py work/series15 --workers 4
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import hashlib
from itertools import product
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

import maps14 as old
from maps14 import (ADDRESSES, ALPHA, AXES, BRANCHES, CORNERS, GAINS, OTHER, SHAPE, SILENT,
                    TICKS, TOL, WIDTH, crossing, grid, predict, prior, read_paths, require, table)
from equations import tip_response
from stem import active
import numpy as np
from scipy.signal import lfilter


PREVIOUS = Path("../U05-14/work/series14")
PANELS = {"P29": (29, (117, 338, 204, 465)), "P33": (33, (144, 402, 213, 306)),
          "P37": (37, (126, 342, 216, 443)), "P41": (41, (154, 390, 239, 319)),
          "P45": (45, (196, 448, 274, 372)), "P49": (49, (109, 317, 178, 422))}
SETS = {"old": ("P29", "P33"), "new": ("P37", "P41", "P45", "P49")}
ARMS = ("R", "JM", "JG", "JN", "JP")
PATTERNS = ("00", "30", "03", "21", "12", "40", "04", "31", "13", "22", "back")
SCENARIOS = tuple(product(ARMS, PATTERNS))
BASES = {"R": "R", "M": "JM", "G": "JG", "N": "JN"}
IDS = tuple(f"T{code}{i:02d}" for code in GAINS for start, _ in PANELS.values()
            for i in range(start, start+4))
OLD_IDS = {key for key in IDS if int(key[-2:]) < 37}


def centers(i):
    for start, cycle in PANELS.values():
        if start <= i < start+4:
            return dict(enumerate(zip(cycle, cycle[1:]+cycle[:1]), start))
    raise ValueError(f"unknown U05.15 target {i}")


def space(root):
    # 32 GiB host reserve plus a staged archive, final copy and metadata.
    require(shutil.disk_usage(root).free >= 35*2**30, "comparison host disk reserve")


def read_case(folder):
    fixed = float((folder/"old.tsv").read_text(encoding="utf-8-sig"))
    require(0. < fixed < 1., f"{folder} return threshold")
    choices, by_design = {}, {}
    for arm, name, value in table(folder/"arms.tsv", "arm design threshold"):
        th = float(value)
        require(arm in ARMS and arm not in choices and 0. < th <= 1., f"{folder} arm {arm}")
        allowed = {"R00"} if arm == "R" else {"R00", "J01", "J02"}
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
    if delta != 4:
        return old.drive(address, middle, delta, gain)
    raw = bytearray(grid.levels(address, middle))
    require(raw[520:540] == bytes([1])*WIDTH, "last pulse")
    raw[520:540] = bytes(WIDTH)
    raw[524:544] = bytes([1])*WIDTH
    return active(bytes(raw), gain)


@lru_cache(maxsize=20)
def inputs(address, delta, gain):
    if delta != 4:
        return old.inputs(address, delta, gain)
    return [drive(address, middle, delta, gain) for middle in grid.allowed(address)]


@lru_cache(maxsize=8)
def tips4(address, gain, contacts):
    return np.stack([tip_response(raw, contacts) for raw in inputs(address, 4, gain)])


@lru_cache(maxsize=12)
def wave4(address, gain, contacts, length):
    wave = tips4(address, gain, contacts)
    for _ in range(length):
        wave = lfilter([ALPHA], [1., ALPHA-1.], wave, axis=1)
    return wave


def line(paths, address, delta, gain):
    if delta != 4:
        return old.line(paths, address, delta, gain)
    out = np.zeros((len(grid.allowed(address)), TICKS))
    for p in paths:
        if p.address == address:
            wave = wave4(address, gain, p.contacts, p.length)
            out[:, p.delay:] += wave[:, :TICKS-p.delay]
    return out


def validate(a, b, paths, gain, delta, own, threshold, first, sensitive):
    """Check time-domain voltages independently of the pruned grid scan."""
    if 4 not in delta:
        return old.validate(a, b, paths, gain, delta, own, threshold, first, sensitive)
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
        with np.load(PREVIOUS/"grid14.npz", allow_pickle=False) as archive:
            original = archive[key]
        require(original.shape == (len(old.SCENARIOS), *SHAPE), key+" previous grid")
    data = np.empty((len(SCENARIOS), *SHAPE), dtype=np.int16)
    meta = {arm: {} for arm in ARMS}
    for pattern in PATTERNS:
        back = pattern == "back"
        gain = GAINS[OTHER[code] if back else code]
        delta = (0, 0) if back else tuple(map(int, pattern))
        shared = {}
        for arm in ARMS:
            name, paths, value = choices[arm]
            shared.setdefault((paths, fixed if back else value), []).append(arm)
        for (paths, th), owners in shared.items():
            a, b = [line(paths, addr, d, gain) for addr, d in zip(ADDRESSES, delta, strict=True)]
            ticks, near, sensitive, scanned = grid.first_maps(a, b, np.array([th, 1.]))
            first = ticks[0]
            info = validate(a, b, paths, gain, delta, own, th, first, sensitive[0])
            for arm in owners:
                name = choices[arm][0]
                data[SCENARIOS.index((arm, pattern))] = first
                meta[arm][pattern] = dict(info, design=name, step=int(name[1:]), gain=gain,
                                          delta=delta, threshold=th, admitted=th < 1.,
                                          owner=owners[0], peak_within_tolerance=near[0],
                                          scanned_ticks=scanned)
                for label, item in info["corners"].items():
                    require(item["first"] == trials[arm, pattern, label],
                            f"{key} {arm} {pattern} {label} direct tick")
                if key in OLD_IDS and (arm, pattern) in indices:
                    require(np.array_equal(first, original[indices[arm, pattern]]),
                            f"{key} {arm} {pattern} differs from U05.14")
    require(all(set(m) == set(PATTERNS) for m in meta.values()), key+" map coverage")
    return key, data, meta


def group(arm, stacks, first, rows, masks):
    item, errors, introduced = old.group(arm, stacks, first, rows, masks)
    observed = first[arm]
    missed = errors["early"] | errors["late"] | errors["silent"]
    for label, base in BASES.items():
        if "vs_"+label in item:
            continue
        ref = first[base]
        diff = item["vs_"+label] = prior.difference(ref, observed, masks)
        introduced[base] = (missed & prior.timely(ref)) | (errors["far"] & (ref == SILENT))
        require(item["misses"] == diff["miss_introduced"] + diff["miss_both"]
                and item["far"] == diff["false_introduced"] + diff["false_both"]
                and int(masks["positive"][~prior.timely(ref)].sum()) ==
                diff["miss_corrected"] + diff["miss_both"]
                and int(masks["far"][ref < SILENT].sum()) ==
                diff["false_corrected"] + diff["false_both"]
                and int(introduced[base].sum()) == diff["miss_introduced"] + diff["false_introduced"],
                f"error partition {arm} vs {base}")
    require(set(introduced) == set(BASES.values()), arm+" comparison coverage")
    return item, errors, introduced


def witnesses(root, ids, panel, arm, pattern, stacks, rows, errors, introduced):
    """Include new errors even when the first few failures are shared."""
    examples = []
    for kind, invalid in errors.items():
        if not invalid.any():
            continue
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


def compare_panel(root, ids, panel, models, arrays):
    start = PANELS[panel][0]
    _, masks = grid.regions(list(centers(start).values()))
    detail, examples = {arm: {} for arm in ARMS}, []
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
    return detail, examples


def collect(panels):
    return {arm: {pattern: prior.aggregate([p[arm][pattern] for p in panels])
                  for pattern in PATTERNS} for arm in ARMS}


def run(root, archive, indices, workers):
    """Keep only four full map arrays at a time. Verify each member after compression."""
    groups, models, examples, digests = {}, {}, [], {}
    with tempfile.SpooledTemporaryFile(max_size=64*2**20, dir=root) as staged:
        with zipfile.ZipFile(staged, mode="w", compression=zipfile.ZIP_DEFLATED,
                             compresslevel=3) as z, ProcessPoolExecutor(max_workers=workers) as pool:
            for code in GAINS:
                panels = groups[code] = {}
                for panel, (start, _) in PANELS.items():
                    ids = [f"T{code}{i:02d}" for i in range(start, start+4)]
                    arrays = {}
                    for key, ticks, info in pool.map(compute, [(root, key, indices) for key in ids]):
                        space(root)
                        require(key in ids and key not in models and ticks.dtype == np.int16 and
                                ticks.shape == (len(SCENARIOS), *SHAPE) and
                                (ticks >= 0).all() and (ticks <= SILENT).all(), key+" array")
                        arrays[key], models[key] = ticks, info
                        digests[key] = hashlib.sha256(ticks).digest()
                        with z.open(key+".npy", mode="w") as member:
                            np.lib.format.write_array(member, ticks, allow_pickle=False)
                        print(key, "checked", flush=True)
                    panels[panel], cases = compare_panel(root, ids, panel, models, arrays)
                    examples.extend(cases)
                    del arrays, ticks
        require(set(models) == set(IDS), "transition coverage")
        space(root)
        staged.seek(0)
        with archive.open("xb") as dest:
            shutil.copyfileobj(staged, dest, length=2**20)
    with np.load(archive, allow_pickle=False) as copy:
        require(set(copy.files) == set(IDS) and len(copy.files) == len(IDS), "map archive IDs")
        for key in IDS:
            ticks = copy[key]
            require(ticks.dtype == np.int16 and ticks.shape == (len(SCENARIOS), *SHAPE)
                    and hashlib.sha256(ticks).digest() == digests[key], key+" map archive")
    totals, sets = {}, {kind: {} for kind in SETS}
    for code, panels in groups.items():
        totals[code] = collect(list(panels.values()))
        for kind, names in SETS.items():
            sets[kind][code] = collect([panels[name] for name in names])
        require(collect([sets[kind][code] for kind in SETS]) == totals[code], "stratum totals")
    return models, groups, totals, sets, examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    cfg = parser.parse_args()
    root = cfg.root
    archive, report = root/"grid15.npz", root/"maps15.json"
    space(root)
    require(not archive.exists() and not report.exists(), "choose clean map output paths")
    require(AXES == (range(41, 500), range(81, 500)) and ADDRESSES == (12, 73)
            and TICKS == SILENT == 1600 and WIDTH == 20 and len(set(IDS)) == 48, "grid profile")
    previous = json.loads((PREVIOUS/"maps14.json").read_text())
    require(previous["ok"] and OLD_IDS <= set(previous["models"])
            and previous["scenarios"] == list(map(list, old.SCENARIOS)), "U05.14 controls")
    indices = {(a, p): previous["scenarios"].index([a, p])
               for a, p in product(("R", "JM", "JG"), old.PATTERNS)}
    models, groups, totals, sets, examples = run(root, archive, indices, cfg.workers)
    unique = [model[arm][pattern] for model in models.values() for arm, pattern in SCENARIOS
              if model[arm][pattern]["owner"] == arm]
    designs = sum(len({v["00"]["design"] for v in m.values()}) for m in models.values())
    pairs = SHAPE[0]*SHAPE[1]
    stats = dict(ok=True, pairs=pairs, transitions=len(models),
                 cells=len(models)*len(SCENARIOS)*pairs, unique_cells=len(unique)*pairs,
                 direct_matches=len(models)*len(SCENARIOS)*len(CORNERS),
                 distinct_designs=designs, distinct_direct_matches=len(unique)*len(CORNERS),
                 matched_U05_14=len(OLD_IDS)*len(indices),
                 ambiguous_unique=sum(r["ambiguous_first_tick"] for r in unique),
                 full_checks=sum(r["checked"] for r in unique),
                 full_differences=sum(r["near_threshold_differences"] for r in unique),
                 max_predict_error=max(r["max_predict_error"] for r in unique))
    require(stats["direct_matches"] == 10560 and stats["matched_U05_14"] == 288 and
            stats["distinct_direct_matches"] == designs*44, "overlap coverage")
    space(root)
    prior.save(report, dict(stats, axes=[[a.start, a[-1]] for a in AXES], shape=SHAPE,
                            scenarios=SCENARIOS, silent=SILENT, tolerance=TOL,
                            panels=PANELS, partition=SETS, groups=groups, totals=totals, sets=sets,
                            models=models, examples=examples,
                            notes=["First event across four neurons, positive window 520..1020 inclusive.",
                                   "Old and new centers are reported separately in sets.",
                                   "Back uses the prior gain and threshold on selected paths.",
                                   "vs_R, vs_M, vs_G and vs_N refer to R, JM, JG and JN.",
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
