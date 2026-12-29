"""Verify U05.03 traces on user-X99. Run from U05-03 with tools/equations.py."""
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
BASELINE = Path("../U05-02/work/series02")
CODES = ("A", "H", "C10", "C20", "V10", "V20")
IDS = tuple(f"{code}{i:02d}" for code in CODES for i in range(1, 9))
CYCLES = ((120, 320, 220, 420, 120), (145, 355, 235, 405, 145))
HEADER = ["trial", "tick", "a", "b", "v", "out"]
FILES = ("trace.tsv", "threshold.tsv", "paths.tsv", "cold.tsv")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stimuli(i):
    """Derive level sequences independently of the emitted files."""
    panel = (i - 1) // 4
    cycle = CYCLES[panel]
    tests = {}
    for j, (a, b) in enumerate(zip(cycle, cycle[1:]), 4 * panel + 1):
        tests[f"refP{j}"] = (20, a, 520, 60, b, 520)
        tests[f"refN{j}"] = (20, b, 520, 60, a, 520)
    own = tests[f"refP{i}"]
    tests[f"shiftP{i}"] = tuple(t + 37 for t in own)
    for line, k in (("A", 1), ("B", 4)):
        for dt in (-32, -5, 5, 32):
            tests[f"{line}{dt:+d}"] = own[:k] + (own[k]+dt,) + own[k+1:]
    for dt in (10, 20, 30, 60):
        tests[f"X+{dt}"] = (20, own[1]+dt, 520, 60, own[4]+dt, 520)
    empty = (None,) * 3
    events = dict(tests, quiet=empty*2, lineA=own[:3]+empty, lineB=empty+own[3:])
    for k in range(6):
        events[f"drop{k+1}"] = own[:k] + (None,) + own[k+1:]
    require(len(tests) == 21 and len(set(events.values())) == 30, "stimulus coverage")
    levels = {}
    for name, sequence in events.items():
        values = np.zeros((2, N), dtype=np.uint8)
        for j in (0, 1):
            row = [t for t in sequence[3*j:3*j+3] if t is not None]
            require(all(b-a > 20 for a, b in zip(row, row[1:])), f"{name} pulse overlap")
            for t in row:
                require(0 <= t <= N - 20, f"{name} pulse outside trial")
                values[j, t:t+20] = 1
        levels[name] = values
    return levels, set(tests)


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
                raise ValueError(f"{path}:{rows.line_num} unexpected or repeated sample")
            seen[name][tick] = 1
            data[name][tick] = row[2:]
    for name, x in data.items():
        require(all(seen[name]) and np.isfinite(x).all(), f"{path} {name} bad coverage or value")
        require(np.isin(x[:, 3], (0, 1)).all(), f"{path} {name} nonbinary output")
    return data


def calibration(path):
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    require(len(rows) == 1, f"{path} expected one row")
    row = tuple(map(float, rows[0].split("\t")))
    require(len(row) == 6 and np.isfinite(row).all(), f"{path} invalid calibration")
    return row


def cut(low, high):
    if low >= high:
        return 1.0
    threshold = (low + high) / 2
    require(0 < threshold < 1 and low < threshold < high, "unrepresentable interior threshold")
    return threshold


def first(mask):
    ticks = np.flatnonzero(mask)
    return int(ticks[0]) if ticks.size else None


def check_old(folder, stored, data, levels):
    """Compare all old labels by name, including refused arms through calibration."""
    source = BASELINE/folder.name
    require((source/"paths.tsv").read_bytes() == (folder/"paths.tsv").read_bytes(),
            "paths differ from U05.02")
    require(stored == calibration(source/"threshold.tsv"), "thresholds differ from U05.02")
    old_names = {k for k in data if not k.startswith(("X+", "k0_X+", "k1_X+"))}
    archive = read_traces(source/"trace.tsv", old_names)
    for name, previous in archive.items():
        require(data[name].tobytes() == previous.tobytes(), f"U05.02 changed at {name}")
    return len(old_names & levels.keys()), len(old_names - levels.keys())


def check(folder):
    key = folder.name
    i = int(key[-2:])
    own_name = f"refP{i}"
    paths = read_paths(folder/"paths.tsv")
    levels, tests = stimuli(i)
    stored = calibration(folder/"threshold.tsv")
    admitted = [stored[j] != 1 for j in (2, 5)]
    fired = {f"k{k}_{n}": n for k in (0, 1) if admitted[k] for n in tests}
    data = read_traces(folder/"trace.tsv", set(levels) | set(fired))
    cold = read_traces(folder/"cold.tsv", {own_name}, header=False)
    require(cold[own_name].tobytes() == data[own_name].tobytes(), "cold replay differs")
    legacy = (0, 0)
    if i <= 4 and key[:-2] in ("A", "H"):
        legacy = check_old(folder, stored, data, levels)

    projected = {}
    max_error = 0.0
    for name, x in data.items():
        signals = levels[fired.get(name, name)]
        require(np.array_equal(x[:, :2], signals.T), f"{name} input levels")
        if name in fired:
            continue
        require(not x[:, 3].any() and x[:, 2].max() < 1, f"{name} not subthreshold")
        expected, _ = predict(paths, {12: signals[0].tobytes(), 73: signals[1].tobytes()})
        error = float(np.max(np.abs(expected - x[:, 2])))
        require(error <= TOL, f"{name} equation mismatch {error}")
        max_error = max(max_error, error)
        projected[name] = expected

    own = data[own_name][:, 2]
    high = float(own[520:1021].max())
    low0 = float(max(own[:520].max(), own[1021:].max(),
                     *(data[k][:, 2].max() for k in ("quiet", "lineA", "lineB"))))
    low1 = float(max(low0, *(data[f"drop{j}"][:, 2].max() for j in range(1, 7))))
    thresholds = (cut(low0, high), cut(low1, high))
    require(stored == (low0, high, thresholds[0], low1, high, thresholds[1]),
            f"calibration mismatch at {stored}")
    require(thresholds[1] >= thresholds[0], "threshold decreased")

    first_ticks = {}
    silent = 0
    for name in sorted(tests):
        ticks = []
        for k, threshold in enumerate(thresholds):
            if not admitted[k]:
                ticks.append(None)
                continue
            tick = first(data[f"k{k}_{name}"][:, 3] == 1)
            measured = first(data[name][:, 2] >= threshold)
            predicted = first(projected[name] >= threshold)
            require(tick == measured == predicted,
                    f"K{k} {name} first response {tick}, measured {measured}, calculated {predicted}")
            ticks.append(tick)
            silent += int(tick is None)
        if ticks[1] is not None:
            require(ticks[0] is not None and ticks[1] >= ticks[0], f"{name} new or earlier crossing")
        first_ticks[name] = ticks
    return dict(admitted=admitted, first=first_ticks, checked_trials=len(levels),
                checked_ticks=N*len(levels), max_abs_error=max_error, cold_checked=1,
                legacy_subthreshold=legacy[0], legacy_firing=legacy[1],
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
    totals.update(ok=True, partial=args.partial, missing=missing, checked_models=len(models),
                  max_abs_error=max(row["max_abs_error"] for row in models.values()))
    with dest.open("x", encoding="utf-8") as out:
        json.dump(dict(totals, models=models), out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main()
