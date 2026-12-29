"""Verify U05.05 inputs, common segments, calibration and native events on user-X99."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import os
from pathlib import Path

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[var] = "1"

import numpy as np

from equations import TOL, predict, read_paths
from stem import active


N = 1600
BASELINE = Path("../U05-04/work/series04")
PANELS = ("old", "mixed", "new01", "new02")
CYCLES = ((120, 320, 220, 420), (168, 378, 268, 438),
          (104, 301, 191, 477), (139, 352, 229, 459))
EDGES = ((41, 81), (50, 90), (490, 490), (499, 499))
GAINS = {"D": None, "S12": 1.2, "R12": 1.2, "S16": 1.6, "R16": 1.6}
IDS = tuple(f"{code}{i:02d}" for code in GAINS for i in range(1, 17))
HEADER = ["trial", "tick", "a", "b", "sa", "sb", "v", "out"]
OLD_HEADER = ["trial", "tick", "a", "b", "v", "out"]
FILES = ("trace.tsv", "threshold.tsv", "paths.tsv", "design.txt", "cold.tsv")
RULES = ("fixed", "calibrated")
PREFIX = ("f_", "k_")
FIELDS = ("evaluated", "silent", "early", "late", "repeat", "truncated", "first_timely", "count")


def require(test, detail):
    if not test:
        raise ValueError(detail)


def levels(name, sequence):
    values = np.zeros((2, N), dtype=np.uint8)
    for j in (0, 1):
        row = [t for t in sequence[3*j:3*j+3] if t is not None]
        require(all(b-a > 20 for a, b in zip(row, row[1:])), f"{name} pulse overlap")
        for t in row:
            require(0 <= t <= N - 20, f"{name} pulse outside trial")
            values[j, t:t+20] = 1
    return values


def centers(i):
    require(1 <= i <= 16, "target index")
    panel = (i-1)//4
    cycle = CYCLES[panel]
    return dict(enumerate(zip(cycle, cycle[1:]+cycle[:1]), 4*panel+1))


def stimuli(i):
    """Return all 38 input level arrays (2 x 1600) and the 29 firing trial labels."""
    tests = {}
    for j, (a, b) in centers(i).items():
        tests[f"refP{j}"] = (20, a, 520, 60, b, 520)
        tests[f"refN{j}"] = (20, b, 520, 60, a, 520)
        for dx, x in ((-20, "m"), (20, "p")):
            for dy, y in ((-20, "m"), (20, "p")):
                tests[f"corner{j}_{x}{y}"] = (20, a+dx, 520, 60, b+dy, 520)
    own = tests[f"refP{i}"]
    tests[f"shiftP{i}"] = tuple(t+37 for t in own)
    for k, (a, b) in enumerate(EDGES, 1):
        tests[f"edge{k}"] = (20, a, 520, 60, b, 520)
    blank = (None,) * 3
    events = dict(tests, quiet=blank*2, lineA=own[:3]+blank, lineB=blank+own[3:])
    for k in range(6):
        events[f"drop{k+1}"] = own[:k] + (None,) + own[k+1:]
    require(len(tests) == 29 and len(set(events.values())) == 38, "stimulus coverage")
    return {k: levels(k, row) for k, row in events.items()}, set(tests)


def read_traces(path, names, header=True, columns=HEADER):
    data = {n: np.empty((N, len(columns)-2), dtype=np.float64) for n in names}
    seen = {n: bytearray(N) for n in names}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if header:
            require(next(rows, None) == columns, f"{path} header")
        for row in rows:
            if len(row) != len(columns):
                raise ValueError(f"{path}:{rows.line_num} row width")
            name, tick = row[0], int(row[1])
            if name not in data or not 0 <= tick < N or seen[name][tick]:
                raise ValueError(f"{path}:{rows.line_num} unexpected or repeated sample {name} {tick}")
            seen[name][tick] = 1
            data[name][tick] = row[2:]
    for name, x in data.items():
        require(all(seen[name]) and np.isfinite(x).all(), f"{path} {name} bad coverage or value")
        require(np.isin(x[:, -1], (0, 1)).all(), f"{path} {name} nonbinary output")
    return data


def calibration(path, size=4):
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    require(len(rows) == 1, f"{path} expected one row")
    row = tuple(map(float, rows[0].split("\t")))
    require(len(row) == size and np.isfinite(row).all(), f"{path} invalid calibration")
    return row


def cut(low, high, value):
    return value if 0 < value < 1 and low < value < high else 1.0


def calibrate(v, i):
    own = v[f"refP{i}"]
    controls = ["quiet", "lineA", "lineB"] + [f"drop{k}" for k in range(1, 7)]
    lower = float(max(own[:520].max(), own[1021:].max(), *(v[k].max() for k in controls)))
    upper = float(own[520:1021].max())
    k1 = cut(lower, upper, (lower + upper) / 2)
    corners = [v[f"corner{i}_{d}"] for d in ("mm", "mp", "pm", "pp")]
    lo = float(max(lower, *(max(x[:520].max(), x[1021:].max()) for x in corners)))
    hi = float(min(upper, *(x[520:1021].max() for x in corners)))
    k2 = cut(lo, hi, min(k1, hi-(hi-lo)/32)) if k1 != 1 else 1.0
    return lo, hi, k2


def check_old(folder, i, stored, data, events, tests):
    """Map old 01..04 and mixed 05..08 back to Corners 01..04 and 13..16."""
    offset = 0 if i <= 4 else 8
    source = BASELINE/f"V20{i+offset:02d}"
    require((source/"paths.tsv").read_bytes() == (folder/"paths.tsv").read_bytes(),
            "paths differ from U05.04")
    previous = calibration(source/"threshold.tsv", 9)
    require(stored[1:] == previous[3:6], "K2 calibration differs from U05.04")
    mapping = {n: n for n in set(events)-tests}
    mapping[f"shiftP{i}"] = f"shiftP{i+offset}"
    for j in centers(i):
        for prefix in ("refP", "refN"):
            mapping[f"{prefix}{j}"] = f"{prefix}{j+offset}"
        for suffix in ("mm", "mp", "pm", "pp"):
            mapping[f"corner{j}_{suffix}"] = f"corner{j+offset}_{suffix}"
    common = set(mapping) & tests
    require(len(mapping) == 34 and len(common) == 25, "legacy coverage")
    other = {f"{line}{d:+d}" for line in "AB" for d in (-32, -5, 5, 32)}
    other.update(f"X+{d}" for d in (10, 30, 60))
    archive_tests = {mapping[n] for n in common} | other
    names = set(mapping.values()) | other
    for k, th in enumerate(previous[2::3], 1):
        if th != 1:
            names.update(f"k{k}_{n}" for n in archive_tests)
    archive = read_traces(source/"trace.tsv", names, columns=OLD_HEADER)
    for name, old in mapping.items():
        require(data[name][:, (0, 1, 4, 5)].tobytes() == archive[old].tobytes(),
                f"U05.04 changed at {name}")
        if name in common and previous[5] != 1:
            for prefix in PREFIX:
                require(data[prefix+name][:, (0, 1, 4, 5)].tobytes() == archive["k2_"+old].tobytes(),
                        f"U05.04 changed at {prefix}{name}")
    return len(mapping), len(common) if previous[5] != 1 else 0


def check_paths(folder, i):
    paths = read_paths(folder/"paths.tsv")
    design = (folder/"design.txt").read_text(encoding="utf-8-sig").split()
    require(design[:6] == ["U05W1", "W", "2", "12", "73", "6"] and
            list(map(int, design[6:])) == [v for path in paths for v in path],
            "saved design differs from paths")
    a, b = centers(i)[i]
    expected = [(addr, 520-t) for addr, ticks in ((12, (20, a, 520)), (73, (60, b, 520)))
                for t in ticks]
    require([(p.address, p.target_lag) for p in paths] == expected, "path identity")
    for j, p in enumerate(paths):
        require(1 <= p.delay <= 641, f"path {j+1} delay")
        if j in (1, 4):
            require(24 <= p.length <= 26 and 1 <= p.contacts <= 3, "internal V20 path")
        else:
            require((p.length, p.contacts) == (1, 1), "anchor V20 path")
    return paths


def events_in(name, wave):
    fronts = np.flatnonzero(np.diff(wave.astype(np.int8), prepend=0) == 1).tolist()
    delta = 37 if name.startswith("shift") else 0
    lo, hi = 520+delta, 1020+delta
    return fronts, dict(evaluated=1, silent=int(not fronts),
                        early=sum(t < lo for t in fronts), late=sum(t > hi for t in fronts),
                        repeat=max(len(fronts)-1, 0), truncated=int(wave[-1]),
                        first_timely=int(bool(fronts) and lo <= fronts[0] <= hi), count=len(fronts))


def check(folder):
    key = folder.name
    i, code = int(key[-2:]), key[:-2]
    paths = check_paths(folder, i)
    events, tests = stimuli(i)
    stored = calibration(folder/"threshold.tsv")
    thresholds = (stored[0], stored[3])
    require(all(0 < th <= 1 for th in thresholds), "invalid threshold")
    admitted = [th != 1 for th in thresholds]
    fired = {prefix+n: n for prefix, ok in zip(PREFIX, admitted) if ok for n in tests}
    data = read_traces(folder/"trace.tsv", set(events) | set(fired))
    own_name = f"refP{i}"
    cold = read_traces(folder/"cold.tsv", {own_name}, header=False)
    require(cold[own_name].tobytes() == data[own_name].tobytes(), "cold replay differs")

    projected, measured, transmitted = {}, {}, {}
    max_error = 0.
    gain = GAINS[code]
    for name, raw in events.items():
        source = [line.tobytes() for line in raw]
        sent = source if gain is None else [active(line, gain) for line in source]
        transmitted[name] = np.column_stack([np.frombuffer(line, dtype=np.uint8) for line in sent])
        x = data[name]
        require(not x[:, 5].any() and x[:, 4].max() < 1, f"{name} not subthreshold")
        expected, _ = predict(paths, {12: sent[0], 73: sent[1]})
        error = float(np.max(np.abs(expected - x[:, 4])))
        require(error <= TOL, f"{name} equation mismatch {error}")
        max_error = max(max_error, error)
        projected[name], measured[name] = expected, x[:, 4]
    for name, x in data.items():
        base = fired.get(name, name)
        require(np.array_equal(x[:, :2], events[base].T), f"{name} input levels")
        require(np.array_equal(x[:, 2:4], transmitted[base]), f"{name} stem levels")
    calculated = calibrate(measured, i)
    require(stored[1:] == calculated, f"calibration mismatch {stored} vs {calculated}")
    predicted_calibration = calibrate(projected, i)
    require(max(abs(x-y) for x, y in zip(calculated, predicted_calibration)) <= TOL,
            f"independent calibration mismatch {predicted_calibration}")
    legacy = (0, 0)
    if code == "D":
        require(thresholds[0] == thresholds[1], "D changed calibration")
        if i <= 8:
            legacy = check_old(folder, i, stored, data, events, tests)
    counts = {rule: dict.fromkeys(FIELDS, 0) for rule in RULES}
    first_ticks, responses = {}, {}
    for name in sorted(tests):
        ticks, recorded = [], []
        for j, rule in enumerate(RULES):
            if not admitted[j]:
                ticks.append(None)
                recorded.append(None)
                continue
            output = data[PREFIX[j]+name]
            fronts, values = events_in(name, output[:, 5])
            tick = fronts[0] if fronts else None
            th = thresholds[j]
            m = np.flatnonzero(measured[name] >= th)[:1].tolist()
            p = np.flatnonzero(projected[name] >= th)[:1].tolist()
            require(fronts[:1] == m == p, f"{rule} {name} first spike {tick} vs {m}, {p}")
            if rule == "calibrated" and (name == own_name or name.startswith(f"corner{i}_")):
                require(values["first_timely"], f"{rule} missed {name}")
            for field in FIELDS:
                counts[rule][field] += values[field]
            ticks.append(tick)
            recorded.append(fronts)
        first_ticks[name], responses[name] = ticks, recorded
        if thresholds[0] == thresholds[1] != 1:
            require(data["f_"+name].tobytes() == data["k_"+name].tobytes(),
                    f"{name} inconsistent identical thresholds")
    return dict(panel=PANELS[(i-1)//4], bounds=stored, admitted=admitted, first=first_ticks,
                fronts=responses, counts=counts, paths=paths, checked_trials=len(events),
                checked_ticks=N*len(events), stem_traces=len(data), max_abs_error=max_error,
                cold_checked=1, legacy_subthreshold=legacy[0], legacy_firing=legacy[1],
                first_checked=len(fired), silent=sum(r["silent"] for r in counts.values()))


def audit(folder):
    try:
        return folder.name, check(folder)
    except Exception as exc:
        raise ValueError(f"{folder.name}: {exc}") from exc


def compare_to_direct(models, partial):
    skipped = []
    for key, row in models.items():
        ref = models.get("D"+key[-2:])
        if ref is None:
            require(partial, f"{key} direct control missing")
            skipped.append(key)
            continue
        require(row["bounds"][0] == ref["bounds"][3], f"{key} fixed threshold differs from D")
        for p, q in zip(row["paths"], ref["paths"], strict=True):
            require(p[:4] == q[:4], f"{key} dendrite or contacts changed")
            if not key.startswith("R"):
                require(p == q, f"{key} unplanned delay change")
    return skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--partial", action="store_true", help="write partial.json only")
    parser.add_argument("--models", nargs="+", choices=IDS, help="explicit subset with --partial")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    args = parser.parse_args()
    if args.models and not args.partial:
        parser.error("--models requires --partial")
    dest = args.root / ("partial.json" if args.partial else "audit.json")
    require(not dest.exists(), f"destination exists: {dest}")
    selected = []
    for key in args.models or IDS:
        folder = args.root/key
        status = folder/"exit"
        ready = all((folder/name).is_file() for name in FILES)
        if status.exists():
            ready = ready and status.read_text().strip() == "0"
        if not ready and args.partial and not args.models:
            continue
        require(ready, f"{key} missing files or unsuccessful run")
        selected.append(folder)
    require(selected and len(set(selected)) == len(selected), "empty or duplicate model selection")
    with ProcessPoolExecutor(max_workers=min(args.workers, len(selected))) as pool:
        models = dict(pool.map(audit, selected))
    missing = sorted(set(IDS)-models.keys())
    require(args.partial or not missing, "incomplete series")
    skipped = compare_to_direct(models, args.partial)
    totals = {k: sum(row[k] for row in models.values()) for k in
              ("checked_trials", "checked_ticks", "stem_traces", "cold_checked",
               "legacy_subthreshold", "legacy_firing", "first_checked", "silent")}
    counts = {rule: {field: sum(m["counts"][rule][field] for m in models.values())
                     for field in FIELDS} for rule in RULES}
    require(totals["first_checked"] == sum(c["evaluated"] for c in counts.values()), "firing count")
    totals.update(ok=True, partial=args.partial, missing=missing, unchecked_direct=skipped,
                  checked_models=len(models), counts=counts,
                  max_abs_error=max(row["max_abs_error"] for row in models.values()))
    with dest.open("x", encoding="utf-8") as out:
        json.dump(dict(totals, models=models), out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main()
