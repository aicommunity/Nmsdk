"""U05.13. Full first-response maps for the frozen K, R, J designs.

From U05-13 run with PYTHONPATH=../U05-12/tools on the comparison server.
Read only the saved designs, thresholds, selected direct observations and
the U05.12 controls. No grid value is used to select a path or a threshold.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import shutil

# prior_maps configures the seven U05.09 panels before importing grid.
import prior_maps as prior
from prior_maps import GAINS, IDS, OTHER, PANELS, SHAPE, SILENT, TOL, AXES, require
import grid
from equations import ADDRESSES, ALPHA, BRANCHES, TICKS, WIDTH, predict, read_paths, tip_response
from settings import centers
from stem import active
import numpy as np
from scipy.signal import lfilter


PREVIOUS = Path("../U05-12/work/series12")
ARMS = ("K", "R", "J")
PATTERNS = ("00", "10", "01", "20", "02", "11", "back")
CORNERS = {"mm": (-20, -20), "mp": (-20, 20), "pm": (20, -20), "pp": (20, 20)}
SCENARIOS = tuple(product(ARMS, PATTERNS))
CONTROL = {"00": "A00_new_k2", "10": "A00_shift12",
           "01": "A00_shift73", "back": "A00_back_old"}


def space(root):
    # 32 GiB host reserve plus a full uncompressed grid and metadata.
    require(shutil.disk_usage(root).free >= 33 * 2**30, "comparison host disk reserve")


def table(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = csv.reader(src, delimiter="\t")
        require(next(rows, None) == columns.split(), str(path)+" header")
        yield from rows


def read_case(folder):
    old = PREVIOUS / folder.name / "A00"
    fixed, k2 = map(float, grid.read_thresholds(old/"threshold.tsv"))
    choices = {}
    for arm, index, value in table(folder/"arms.tsv", "arm step threshold"):
        step, threshold = int(index), float(value)
        require(arm in ARMS and arm not in choices and 0 <= step <= 5 and 0. < threshold <= 1.,
                f"{folder} arm {arm}")
        paths = tuple(read_paths(folder/f"S{step:02d}"/"paths.tsv"))
        require([p.address for p in paths] == [12]*3 + [73]*3, f"{folder} addresses")
        choices[arm] = step, paths, threshold
    require(set(choices) == set(ARMS) and choices["K"] == (0, tuple(read_paths(old/"paths.tsv")), k2)
            and choices["R"][0] == 0, f"{folder} choices or original K2")
    trials = {}
    for arm, pattern, corner, value in table(folder/"first.tsv", "arm pattern corner tick"):
        key, tick = (arm, pattern, corner), int(value)
        require(key not in trials and 0 <= tick <= SILENT, f"{folder} record {key}")
        trials[key] = tick
    require(set(trials) == set(product(ARMS, PATTERNS, CORNERS)), f"{folder} incomplete corners")
    return fixed, choices, trials


def drive(address, middle, delta, gain):
    # Preserve the width and move both edges of just the final pulse. Reset
    # once per complete line, so the active segment keeps the earlier history.
    raw = bytearray(grid.levels(address, middle))
    require(raw[520:540] == bytes([1])*WIDTH and delta in (0, 1, 2), "last onset")
    raw[520:540] = bytes(WIDTH)
    raw[520+delta:540+delta] = bytes([1])*WIDTH
    return active(bytes(raw), gain)


@lru_cache(maxsize=10)
def inputs(address, delta, gain):
    return [drive(address, middle, delta, gain) for middle in grid.allowed(address)]


@lru_cache(maxsize=16)
def tips(address, delta, gain, contacts):
    return np.stack([tip_response(raw, contacts) for raw in inputs(address, delta, gain)])


@lru_cache(maxsize=24)
def response(address, delta, gain, contacts, length):
    signal = tips(address, delta, gain, contacts)
    for _ in range(length):
        signal = lfilter([ALPHA], [1., ALPHA-1.], signal, axis=1)
    return signal


def line(paths, address, delta, gain):
    total = np.zeros((len(grid.allowed(address)), TICKS))
    for p in paths:
        if p.address == address:
            wave = response(address, delta, gain, p.contacts, p.length)
            total[:, p.delay:] += wave[:, :TICKS-p.delay]
    return total


def crossing(v, threshold):
    return int(np.flatnonzero(v >= threshold).min(initial=SILENT))


def validate(a, b, paths, gain, delta, own, threshold, first, sensitive):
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
        # Independently integrate the six branches, without pruning any ticks.
        full, _ = predict(paths, {addr: inputs(addr, d, gain)[pos]
                                  for addr, d, pos in zip(ADDRESSES, delta, (r, c), strict=True)})
        joined = (a[r]+b[c])/BRANCHES
        worst = max(worst, float(np.max(np.abs(full-joined))))
        exact, predicted = int(first[r, c]), crossing(full, threshold)
        require(exact == crossing(joined, threshold), "pruned scan differs from full scan")
        differences += int(predicted != exact)
        if (u, v) in uncertain:
            low, high = uncertain[u, v]
            require(low <= exact <= high and low <= predicted <= high and low < SILENT,
                    "crossing outside tolerance bounds")
            cells.append([u, v, low, exact, high, predicted, float(joined[low]-threshold)])
        else:
            require(exact == predicted, "first crossing mismatch")
    require(worst <= TOL, "potential reconstruction")
    # Diagnostic margin on the neuron's own 41x41 square, before feedback.
    # This is not a classification by the group of four neurons.
    i, j = x-41, y-81
    peaks = (a[i-20:i+21, None, 520:1021] + b[None, j-20:j+21, 520:1021]).max(axis=2)
    require(peaks.shape == (41, 41), "clipped own square")
    margin = peaks/BRANCHES - threshold
    dr, dc = np.unravel_index(margin.argmin(), margin.shape)
    # Keep the same physical points across all arms, including the two
    # diagnosed U05.12 failures even if a different corner becomes weakest.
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
    root, key, control_indices = task
    new, i = key[1:3], int(key[-2:])
    own = centers(i)[i]
    fixed, choices, trials = read_case(root/key)
    with np.load(PREVIOUS/"grid.npz", allow_pickle=False) as archive:
        original = archive[key]
    require(original.shape[1:] == SHAPE, key+" control grid")
    data = np.empty((len(SCENARIOS), *SHAPE), dtype=np.int16)
    meta = {arm: {} for arm in ARMS}
    for pattern in PATTERNS:
        back = pattern == "back"
        gain = GAINS[OTHER[new] if back else new]
        delta = (0, 0) if back else tuple(map(int, pattern))
        # Equal geometries and thresholds may share a scan only after every
        # arm has been read. Direct observations are always checked separately.
        designs = {}
        for arm in ARMS:
            step, paths, value = choices[arm]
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
                        data[SCENARIOS.index((arm, pattern))] = first
                        meta[arm][pattern] = dict(info, step=choices[arm][0], gain=gain, delta=delta,
                                                  threshold=threshold, admitted=threshold < 1.,
                                                  owner=owners[0], peak_within_tolerance=near[j],
                                                  scanned_ticks=scanned)
                        for name, (dx, dy) in CORNERS.items():
                            tick = int(first[own[0]+dx-41, own[1]+dy-81])
                            require(tick == trials[arm, pattern, name],
                                    f"{key} {arm} {pattern} {name} {tick} vs {trials[arm, pattern, name]}")
                        if arm == "K" and pattern in control_indices:
                            require(np.array_equal(first, original[control_indices[pattern]]),
                                    f"{key} {pattern} differs from U05.12")
    require(all(set(m) == set(PATTERNS) for m in meta.values()), key+" map coverage")
    return key, data, meta


def group(first, ticks, rows, masks, bases):
    hit = first < SILENT
    positive, far = masks["positive"], masks["far"]
    early = positive & (first < 520)
    late = positive & (first > 1020) & hit
    silent = positive & ~hit
    false = far & hit
    bad = early | late | silent
    complete = all(r["admitted"] for r in rows)
    item = dict(positive=int(positive.sum()), far_size=int(far.sum()),
                middle_size=int(masks["middle"].sum()), misses=int(bad.sum()),
                early=int(early.sum()), late=int(late.sum()), silent=int(silent.sum()),
                far=int(false.sum()), middle=int((masks["middle"] & hit).sum()),
                centers=int((masks["centers"] & bad).sum()),
                corners=int((masks["corners"] & bad).sum()),
                remaining=int((masks["remaining"] & bad).sum()),
                refused=sum(not r["admitted"] for r in rows),
                passed=int(complete and not bad.any() and not false.any()),
                **prior.uncertainty(ticks, rows, masks))
    require(item["misses"] == item["early"] + item["late"] + item["silent"]
            == item["centers"] + item["corners"] + item["remaining"], "miss partition")
    for arm in ("K", "R"):
        diff = item["vs_"+arm] = prior.difference(bases[arm], first, masks)
        require(item["misses"] == diff["miss_introduced"] + diff["miss_both"]
                and item["far"] == diff["false_introduced"] + diff["false_both"], "error transition")
    return item, dict(early=early, late=late, silent=silent, far=false)


def witnesses(root, ids, panel, arm, pattern, ticks, rows, errors):
    # Deterministic examples for each type of failure. Report the neuron with
    # the largest positive-window margin, or the first firing neuron for a
    # false positive. For silence the full no-feedback trajectory is valid.
    cases = []
    for kind, invalid in errors.items():
        for r, c in np.argwhere(invalid)[:4]:
            x, y = int(r)+41, int(c)+81
            entry = dict(gain=ids[0][1:3], panel=panel, arm=arm, pattern=pattern, kind=kind,
                         x=x, y=y, first=int(ticks[:, r, c].min()))
            alternatives = []
            for key, times, row in zip(ids, ticks, rows, strict=True):
                inputs_at = {addr: drive(addr, middle, d, row["gain"])
                             for addr, middle, d in zip(ADDRESSES, (x, y), row["delta"], strict=True)}
                paths = read_paths(root/key/f"S{row['step']:02d}"/"paths.tsv")
                v, _ = predict(paths, inputs_at)
                th, actual = row["threshold"], int(times[r, c])
                if actual != crossing(v, th):
                    require(any(u == x and w == y and full == crossing(v, th)
                                for u, w, _, _, _, full, _ in row["sensitive_points"]),
                            key+" example crossing")
                peak = int(v.argmax()) if kind == "far" else 520+int(v[520:1021].argmax())
                alternatives.append(dict(key=key, threshold=th, neuron_tick=actual, peak_tick=peak,
                                         predicted_peak=float(v[peak]), margin=float(v[peak]-th)))
            witness = (min(alternatives, key=lambda a: a["neuron_tick"]) if kind == "far"
                       else max(alternatives, key=lambda a: a["margin"]))
            cases.append(dict(entry, **witness))
    return cases


def compare(root, models, arrays):
    groups, totals, examples = {}, {}, []
    for code in GAINS:
        panels = groups[code] = {}
        for panel, (start, _) in PANELS.items():
            ids = [f"T{code}{i:02d}" for i in range(start, start+4)]
            _, masks = grid.regions(grid.centers(panel))
            detail = panels[panel] = {arm: {} for arm in ARMS}
            for pattern in PATTERNS:
                stacks = {arm: np.stack([arrays[k][SCENARIOS.index((arm, pattern))] for k in ids])
                          for arm in ARMS}
                bases = {arm: values.min(axis=0) for arm, values in stacks.items()}
                for arm, ticks in stacks.items():
                    rows = [models[k][arm][pattern] for k in ids]
                    item, errors = group(bases[arm], ticks, rows, masks, bases)
                    detail[arm][pattern] = item
                    if item["misses"] or item["far"]:
                        examples.extend(witnesses(root, ids, panel, arm, pattern, ticks, rows, errors))
        totals[code] = {arm: {pattern: prior.aggregate([p[arm][pattern] for p in panels.values()])
                              for pattern in PATTERNS} for arm in ARMS}
    return groups, totals, examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=4)
    cfg = parser.parse_args()
    root = cfg.root
    archive, report = root/"grid13.npz", root/"maps13.json"
    space(root)
    require(not archive.exists() and not report.exists(), "choose clean map output paths")
    require(AXES == (range(41, 500), range(81, 500)) and ADDRESSES == (12, 73)
            and TICKS == SILENT == 1600 and WIDTH == 20 and len(PANELS) == 7, "grid profile")
    previous = json.loads((PREVIOUS/"grid.json").read_text())
    require(previous["ok"] and set(previous["models"]) == set(IDS), "U05.12 controls")
    indices = {pattern: previous["scenarios"].index(name) for pattern, name in CONTROL.items()}
    models, arrays = {}, {}
    with ProcessPoolExecutor(max_workers=cfg.workers) as pool:
        for key, ticks, info in pool.map(compute, [(root, key, indices) for key in IDS]):
            space(root)
            require(ticks.shape == (len(SCENARIOS), *SHAPE) and
                    (ticks >= 0).all() and (ticks <= SILENT).all(), key+" array")
            arrays[key], models[key] = ticks, info
            print(key, "checked", flush=True)
    require(len(arrays) == 56, "transition coverage")
    groups, totals, examples = compare(root, models, arrays)
    unique = [model[arm][pattern] for model in models.values() for arm, pattern in SCENARIOS
              if model[arm][pattern]["owner"] == arm]
    pairs = SHAPE[0]*SHAPE[1]
    stats = dict(ok=True, pairs=pairs, transitions=len(models),
                 cells=len(models)*len(SCENARIOS)*pairs, unique_cells=len(unique)*pairs,
                 direct_matches=len(models)*len(SCENARIOS)*len(CORNERS),
                 matched_U05_12=len(models)*len(indices),
                 ambiguous_unique=sum(r["ambiguous_first_tick"] for r in unique),
                 full_checks=sum(r["checked"] for r in unique),
                 full_differences=sum(r["near_threshold_differences"] for r in unique),
                 max_predict_error=max(r["max_predict_error"] for r in unique))
    space(root)
    with archive.open("xb") as f:
        np.savez_compressed(f, **arrays)
    with np.load(archive, allow_pickle=False) as copy:
        require(set(copy.files) == set(IDS) and all(np.array_equal(copy[k], v) for k, v in arrays.items()),
                "map archive")
    prior.save(report, dict(stats, axes=[[a.start, a[-1]] for a in AXES], shape=SHAPE,
                            scenarios=SCENARIOS, silent=SILENT, tolerance=TOL,
                            groups=groups, totals=totals, models=models, examples=examples,
                            notes=["First event across four neurons, positive window 520..1020 inclusive.",
                                   "Positive counts include all centers and corners. 20, 02, 11 are held out.",
                                   "Back uses the old gain and old threshold with the selected paths.",
                                   "Examples are the first four points of each error kind per group and condition.",
                                   "Margins use no-feedback potential maxima. Only the first crossing is modeled."]))
    for code, arms in totals.items():
        for arm, conditions in arms.items():
            for pattern, row in conditions.items():
                print(code, arm, pattern, row["misses"], row["far"], row["middle"], row["passed"])
    print(stats)


if __name__ == "__main__":
    main()
