"""Reconstruct U05.04 calibrations and native first responses on user-X99."""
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


N = 1600
BASELINE = Path("../U05-03/work/series03")
PANELS = ("old", "fresh", "new01", "new02", "new03", "new04")
CYCLES = ((120, 320, 220, 420), (145, 355, 235, 405), (130, 340, 245, 425),
          (168, 378, 268, 438), (115, 291, 193, 393), (156, 326, 211, 416))
IDS = tuple(f"V20{i:02d}" for i in range(1, 25))
HEADER = ["trial", "tick", "a", "b", "v", "out"]
FILES = ("trace.tsv", "threshold.tsv", "paths.tsv", "cold.tsv")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def levels(name, sequence):
    values = np.zeros((2, N), dtype=np.uint8)
    for j in (0, 1):
        row = [t for t in sequence[3*j:3*j+3] if t is not None]
        require(all(b-a > 20 for a, b in zip(row, row[1:])), f"{name} pulse overlap")
        for t in row:
            require(0 <= t <= N - 20, f"{name} pulse outside trial")
            values[j, t:t+20] = 1
    return values


def stimuli(i):
    """Derive level sequences from the panel definition, independently of logs."""
    panel = (i - 1) // 4
    cycle = CYCLES[panel]
    tests, corners = {}, {}
    for j, (a, b) in enumerate(zip(cycle, cycle[1:]+cycle[:1]), 4 * panel + 1):
        tests[f"refP{j}"] = (20, a, 520, 60, b, 520)
        tests[f"refN{j}"] = (20, b, 520, 60, a, 520)
        for dx, x in ((-20, "m"), (20, "p")):
            for dy, y in ((-20, "m"), (20, "p")):
                corners[f"corner{j}_{x}{y}"] = (20, a+dx, 520, 60, b+dy, 520)
    own = tests[f"refP{i}"]
    tests[f"shiftP{i}"] = tuple(t + 37 for t in own)
    for line, k in (("A", 1), ("B", 4)):
        for dt in (-32, -5, 5, 32):
            tests[f"{line}{dt:+d}"] = own[:k] + (own[k]+dt,) + own[k+1:]
    for dt in (10, 30, 60):
        tests[f"X+{dt}"] = (20, own[1]+dt, 520, 60, own[4]+dt, 520)
    tests.update(corners)
    empty = (None,) * 3
    events = dict(tests, quiet=empty*2, lineA=own[:3]+empty, lineB=empty+own[3:])
    for k in range(6):
        events[f"drop{k+1}"] = own[:k] + (None,) + own[k+1:]
    require(len(tests) == 36 and len(events) == 45, "stimulus coverage")
    return {k: levels(k, row) for k, row in events.items()}, set(tests)


def read_traces(path, names, header=True):
    data = {n: np.empty((N, 4), dtype=np.float64) for n in names}
    seen = {n: bytearray(N) for n in names}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        if header:
            require(next(rows, None) == HEADER, f"{path} header")
        for row in rows:
            if len(row) != len(HEADER):
                raise ValueError(f"{path}:{rows.line_num} row width")
            name, tick = row[0], int(row[1])
            if name not in data or not 0 <= tick < N or seen[name][tick]:
                raise ValueError(f"{path}:{rows.line_num} unexpected or repeated sample {name} {tick}")
            seen[name][tick] = 1
            data[name][tick] = row[2:]
    for name, x in data.items():
        require(all(seen[name]) and np.isfinite(x).all(), f"{path} {name} bad coverage or value")
        require(np.isin(x[:, 3], (0, 1)).all(), f"{path} {name} nonbinary output")
    return data


def calibration(path, size):
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    require(len(rows) == 1, f"{path} expected one row")
    row = tuple(map(float, rows[0].split("\t")))
    require(len(row) == size and np.isfinite(row).all(), f"{path} invalid calibration")
    return row


def cut(low, high, value):
    return value if 0 < value < 1 and low < value < high else 1.0


def first(mask):
    ticks = np.flatnonzero(mask)
    return int(ticks[0]) if ticks.size else None


def check_old(folder, stored, data, events, tests):
    """Match the 30 old silent trials and all admitted K1 trials by their labels."""
    source = BASELINE/folder.name
    require((source/"paths.tsv").read_bytes() == (folder/"paths.tsv").read_bytes(),
            "paths differ from U05.03")
    previous = calibration(source/"threshold.tsv", 6)
    require(stored[:3] == previous[3:], "K1 calibration differs from U05.03")
    i = int(folder.name[-2:])
    labels = {n: n for n in events if not n.startswith("corner")}
    labels["X+20"] = f"corner{i}_pp"
    old_tests = {n for n, new in labels.items() if new in tests}
    require(len(labels) == 30 and len(old_tests) == 21, "legacy coverage")
    expected = set(labels)
    for k in (0, 1):
        if previous[3*k+2] != 1:
            expected.update(f"k{k}_{n}" for n in old_tests)
    archive = read_traces(source/"trace.tsv", expected)
    for name, new in labels.items():
        require(data[new].tobytes() == archive[name].tobytes(), f"U05.03 changed at {name}")
        if name in old_tests and previous[5] != 1:
            require(data["k1_"+new].tobytes() == archive["k1_"+name].tobytes(),
                    f"U05.03 changed at k1_{name}")
    return len(labels), len(old_tests) if previous[5] != 1 else 0


def peaks(x):
    v = x[:, 2]
    return dict(inside=float(v[520:1021].max()), outside=float(max(v[:520].max(), v[1021:].max())),
                tick=520 + int(v[520:1021].argmax()))


def calibrate(data, i):
    own = peaks(data[f"refP{i}"])
    controls = ["quiet", "lineA", "lineB"] + [f"drop{k}" for k in range(1, 7)]
    lower = max(own["outside"], *(float(data[k][:, 2].max()) for k in controls))
    upper = own["inside"]
    t1 = cut(lower, upper, (lower + upper) / 2)
    # Other neurons' corners must never enter calibration.
    corners = {f"corner{i}_{d}": peaks(data[f"corner{i}_{d}"]) for d in ("mm", "mp", "pm", "pp")}
    lo = max(lower, *(p["outside"] for p in corners.values()))
    hi = min(upper, *(p["inside"] for p in corners.values()))
    t2 = cut(lo, hi, min(t1, hi-(hi-lo)/32)) if t1 != 1 else 1.0
    t3 = cut(lo, hi, 0.5*lo + 0.5*hi)
    for p in corners.values():
        p["deficit_k1"] = max(0.0, t1 - p["inside"]) if t1 != 1 else None
    return (lower, upper, t1, lo, hi, t2, lo, hi, t3), corners


def check(folder):
    key = folder.name
    i = int(key[-2:])
    own_name = f"refP{i}"
    paths = read_paths(folder/"paths.tsv")
    events, tests = stimuli(i)
    stored = calibration(folder/"threshold.tsv", 9)
    admitted = [stored[j] != 1 for j in (2, 5, 8)]
    fired = {f"k{k}_{n}": n for k, ok in enumerate(admitted, 1) if ok for n in tests}
    data = read_traces(folder/"trace.tsv", set(events) | set(fired))
    cold = read_traces(folder/"cold.tsv", {own_name}, header=False)
    require(cold[own_name].tobytes() == data[own_name].tobytes(), "cold replay differs")
    legacy = (0, 0)
    if i <= 8:
        legacy = check_old(folder, stored, data, events, tests)

    projected = {}
    max_error = 0.0
    for name, x in data.items():
        signals = events[fired.get(name, name)]
        require(np.array_equal(x[:, :2], signals.T), f"{name} input levels")
        if name in fired:
            continue
        require(not x[:, 3].any() and x[:, 2].max() < 1, f"{name} not subthreshold")
        expected, _ = predict(paths, {12: signals[0].tobytes(), 73: signals[1].tobytes()})
        error = float(np.max(np.abs(expected - x[:, 2])))
        require(error <= TOL, f"{name} equation mismatch {error}")
        max_error = max(max_error, error)
        projected[name] = expected

    calculated, corners = calibrate(data, i)
    require(stored == calculated, f"calibration mismatch: stored {stored}, expected {calculated}")
    thresholds = calculated[2::3]
    first_ticks = {}
    silent = 0
    for name in sorted(tests):
        ticks = []
        for k, (ok, threshold) in enumerate(zip(admitted, thresholds), 1):
            if not ok:
                ticks.append(None)
                continue
            tick = first(data[f"k{k}_{name}"][:, 3] == 1)
            measured = first(data[name][:, 2] >= threshold)
            predicted = first(projected[name] >= threshold)
            require(tick == measured == predicted,
                    f"K{k} {name} first response {tick}, measured {measured}, calculated {predicted}")
            if name in corners and k in (2, 3):
                require(tick is not None and 520 <= tick <= 1020, f"K{k} missed {name}")
            ticks.append(tick)
            silent += int(tick is None)
        first_ticks[name] = ticks
    return dict(panel=PANELS[(i-1)//4], admitted=admitted, first=first_ticks, corners=corners,
                checked_trials=len(events), checked_ticks=N*len(events), max_abs_error=max_error,
                cold_checked=1, legacy_subthreshold=legacy[0], legacy_firing=legacy[1],
                first_checked=len(fired), silent=silent)


def audit(folder):
    try:
        return folder.name, check(folder)
    except Exception as exc:
        raise ValueError(f"{folder.name}: {exc}") from exc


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
    missing = sorted(set(IDS) - models.keys())
    require(args.partial or not missing, "incomplete series")
    totals = {k: sum(row[k] for row in models.values()) for k in
              ("checked_trials", "checked_ticks", "cold_checked", "legacy_subthreshold",
               "legacy_firing", "first_checked", "silent")}
    own = [c for m in models.values() for c in m["corners"].values()]
    deficits = [c["deficit_k1"] for c in own if c["deficit_k1"] is not None]
    totals.update(ok=True, partial=args.partial, missing=missing, checked_models=len(models),
                  max_abs_error=max(row["max_abs_error"] for row in models.values()),
                  own_corners=len(own), corner_peak_min=min(c["inside"] for c in own),
                  corner_peak_max=max(c["inside"] for c in own), k1_evaluated=len(deficits),
                  k1_below=sum(d > 0 for d in deficits), k1_max_deficit=max(deficits, default=None))
    with dest.open("x", encoding="utf-8") as out:
        json.dump(dict(totals, models=models), out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main()
