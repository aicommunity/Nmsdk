"""First crossings for every novel relocation of one middle input spike.

Run on the comparison server from U05-02: python3 tools/sweep.py work/series02
The two thresholds are read as fixed inputs. This is a calculation before
output feedback, not a reconstruction of spike trains after the first event.
"""
import csv
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from equations import ADDRESSES, ALPHA, BRANCHES, TICKS, TOL, WIDTH, predict, read_paths, tip_response


BASE = Path("../U05/work/series01")
OWN = ((120, 320), (320, 220), (220, 420), (420, 120))
OPEN = set(OWN) | {(b, a) for a, b in OWN}
START = {12: 20, 73: 60}
END = 520
NATIVE = (-32, -5, 5, 32)
SILENT = TICKS


def require(condition, message):
    if not condition:
        raise ValueError(message)


def allowed(address):
    return range(START[address] + WIDTH + 1, END - WIDTH)


def panel():
    # One physical (a,b) can be produced from two different demonstrations.
    indexed = {}
    own_rows = [[] for _ in OWN]
    distance = []
    probes = [{} for _ in OWN]
    for i, original in enumerate(OWN):
        for line, address in enumerate(ADDRESSES):
            for middle in allowed(address):
                pair = list(original)
                pair[line] = middle
                pair = tuple(pair)
                if pair in OPEN:
                    continue
                delta = middle - original[line]
                require(delta and sum(x != y for x, y in zip(pair, original)) == 1, "relocation")
                if pair not in indexed:
                    indexed[pair] = len(distance)
                    distance.append(abs(delta))
                j = indexed[pair]
                distance[j] = min(distance[j], abs(delta))
                own_rows[i].append((j, abs(delta)))
                if delta in NATIVE:
                    probes[i][f"{'AB'[line]}{delta:+d}"] = j
        require(len(probes[i]) == 8 and len(set(probes[i].values())) == 8, "native subset")
        require(len(set(j for j, _ in own_rows[i])) == len(own_rows[i]), "duplicate in source")
    # Independent count: the union is the grid with either middle coordinate
    # among the four known values, minus their intersections and the open pairs.
    na, nb = (len(allowed(a)) for a in ADDRESSES)
    require(len(indexed) == 4 * (na + nb) - 16 - len(OPEN), "incomplete grid")
    require(all(len(rows) == na + nb - 4 for rows in own_rows), "source coverage")
    return np.array(list(indexed)), np.array(distance), np.array(own_rows), probes


def levels(address, middle):
    raw = np.zeros(TICKS, dtype=np.uint8)
    for tick in (START[address], middle, END):
        raw[tick:tick + WIDTH] = 1
    return raw.tobytes()


@lru_cache(maxsize=8)
def tips(address, contacts):
    # Nonlinear contact integration receives the entire three-spike sequence.
    return np.stack([tip_response(levels(address, t), contacts) for t in allowed(address)])


@lru_cache(maxsize=24)
def response(address, contacts, length):
    # Apply the same passive cascade as equations.soma_response across rows.
    y = tips(address, contacts)
    for _ in range(length):
        y = lfilter([ALPHA], [1.0, ALPHA - 1.0], y, axis=1)
    return y


def line_table(address, paths):
    total = np.zeros((len(allowed(address)), TICKS))
    for p in paths:
        if p.address == address and p.delay < TICKS:
            waves = response(address, p.contacts, p.length)
            total[:, p.delay:] += waves[:, :TICKS - p.delay]
    return total


def read_thresholds(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.reader(src, delimiter="\t"))
    require(len(rows) == 1 and len(rows[0]) == 6, f"{path}: expected two triples")
    items = np.array(rows[0], dtype=float).reshape((2, 3))
    require(np.isfinite(items).all() and items[0, 1] == items[1, 1] and
            items[0, 0] <= items[1, 0] and items[0, 2] <= items[1, 2], f"{path}: calibration")
    for lo, hi, th in items:
        require((lo < th < hi < 1 and th == (lo + hi) / 2) or (lo >= hi and th == 1),
                f"{path}: invalid threshold")
    return items[:, 2]


def crossings(paths, pairs, thresholds, probes):
    a, b = [line_table(address, paths) for address in ADDRESSES]
    ia, ib = (pairs - [allowed(address).start for address in ADDRESSES]).T
    error = 0.0
    for j in [0, len(pairs) - 1, *probes.values()]:
        inputs = {address: levels(address, t) for address, t in zip(ADDRESSES, pairs[j])}
        v, _ = predict(paths, inputs)
        err = float(np.max(np.abs(v - (a[ia[j]] + b[ib[j]]) / BRANCHES)))
        require(err < TOL, f"separable replay differs from predict by {err}")
        error = max(error, err)
    first = np.full((2, len(pairs)), SILENT, dtype=np.int32)
    borderline = [0, 0]
    for start in range(0, len(pairs), 128):
        sl = slice(start, start + 128)
        v = (a[ia[sl]] + b[ib[sl]]) / BRANCHES
        require(np.isfinite(v).all() and v.max() < 1., "invalid subthreshold trace")
        peaks = v.max(axis=1)
        for rule, threshold in enumerate(thresholds):
            if threshold < 1:
                first[rule, sl] = np.where(peaks >= threshold, (v >= threshold).argmax(axis=1), SILENT)
                borderline[rule] += int(np.count_nonzero(np.abs(peaks - threshold) <= TOL))
    require(np.all(first[1] >= first[0]), "earlier crossing after raising threshold")
    return first, error, borderline


def summarize(first, distance, available):
    def counts(mask):
        rows = first[mask & available]
        out = dict(opportunities=int(mask.sum()), evaluated=len(rows))
        for field, event in (("hit", rows < TICKS), ("early", rows < 520),
                             ("inside", (520 <= rows) & (rows <= 1020)),
                             ("late", (rows > 1020) & (rows < TICKS))):
            out[field] = int(event.sum()) if len(rows) else None
        return out
    return {"1-5": counts(distance <= 5), "6-31": counts((5 < distance) & (distance < 32)),
            ">=32": counts(distance >= 32), "all": counts(distance > 0)}


def main(root):
    pairs, distance, own_rows, probes = panel()
    report = dict(unique=len(pairs), by_source=int(own_rows[:, :, 0].size),
                  first_crossing_only=True, max_predict_error=0., native={}, admitted={},
                  peak_within_tolerance={}, groups={})
    for group in "IFDSRAH":
        results, active = [], []
        for i, original in enumerate(OWN):
            key = f"{group}{i+1:02d}"
            paths = read_paths(BASE / key / "paths.tsv")
            expected = [(a, END-t) for a, middle in zip(ADDRESSES, original)
                        for t in (START[a], middle, END)]
            require([(p.address, p.target_lag) for p in paths] == expected, f"{key}: path assignment")
            thresholds = read_thresholds(root / key / "threshold.tsv")
            first, err, borderline = crossings(paths, pairs, thresholds, probes[i])
            report["max_predict_error"] = max(report["max_predict_error"], err)
            report["peak_within_tolerance"][key] = borderline
            report["native"][key] = {label: [int(t) if t != SILENT else None for t in first[:, j]]
                                      for label, j in probes[i].items()}
            report["admitted"][key] = (thresholds < 1).tolist()
            results.append(first)
            active.append(thresholds < 1)
        group_result = []
        for rule in (0, 1):
            selected = np.array(active)[:, rule]
            model_ticks = np.stack(results)[:, rule, :]
            own_ticks = np.take_along_axis(model_ticks, own_rows[:, :, 0], axis=1)
            own = summarize(own_ticks, own_rows[:, :, 1], selected[:, None])
            # Refused models carry SILENT as a sentinel and are excluded from coverage.
            combined = summarize(model_ticks.min(axis=0), distance, selected.any())
            n = int(selected.sum())
            group_result.append(dict(admitted=n, refused=4-n, own=own, combined=combined))
            print(group, rule, n, "own", own["all"]["hit"], "/", own["all"]["evaluated"],
                  "combined", combined["all"]["hit"], "/", combined["all"]["evaluated"],
                  "by distance", *[combined[k]["hit"] for k in ("1-5", "6-31", ">=32")], flush=True)
        report["groups"][group] = group_result
    with (root / "sweep.json").open("x", encoding="utf-8") as dest:
        json.dump(report, dest, indent=2, allow_nan=False)
        dest.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
