"""Verify U05.02 independently on user-X99 after sweep.py. Run from U05-02."""
import csv
import json
import sys
from pathlib import Path

import numpy as np

from equations import TOL, predict, read_paths


N = 1600
BASELINE = Path("../U05/work/series01")
IDS = tuple(f"{code}{i:02d}" for code in "IFDSRAH" for i in range(1, 5))
PAIRS = ((120, 320), (320, 220), (220, 420), (420, 120))
HEADER = ["trial", "tick", "a", "b", "v", "out"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def stimuli(i):
    """Derive every presented level from addresses and ticks, independently of logs."""
    refs = {}
    for j, (a, b) in enumerate(PAIRS, 1):
        refs[f"refP{j}"] = (20, a, 520, 60, b, 520)
        refs[f"refN{j}"] = (20, b, 520, 60, a, 520)
    own = refs[f"refP{i}"]
    refs[f"shiftP{i}"] = tuple(t + 37 for t in own)
    empty = (None,) * 3
    legacy = dict(refs, quiet=empty * 2, lineA=own[:3] + empty, lineB=empty + own[3:])
    drops = {f"drop{k+1}": own[:k] + (None,) + own[k+1:] for k in range(6)}
    moved = {}
    for line, k in (("A", 1), ("B", 4)):
        for dt in (-32, -5, 5, 32):
            moved[f"{line}{dt:+d}"] = own[:k] + (own[k] + dt,) + own[k+1:]
    events = {**legacy, **drops, **moved}
    require(len(set(events.values())) == 26, "duplicate stimulus")
    levels = {}
    for label, sequence in events.items():
        values = np.zeros((2, N), dtype=np.uint8)
        for j in (0, 1):
            row = [t for t in sequence[3*j:3*j+3] if t is not None]
            require(all(b-a > 20 for a, b in zip(row, row[1:])), f"{label} pulse overlap")
            for t in row:
                require(0 <= t <= N - 20, f"{label} bad tick")
                values[j, t:t+20] = 1
        levels[label] = values
    return levels, set(legacy), set(refs), set(moved)


def traces(path, names, previous=False):
    """Read the common columns, retaining the exact IEEE 754 values by tick."""
    header = HEADER + ([f"soma{k}" for k in range(1, 7)] if previous else [])
    data = {n: np.empty((N, 4), dtype=np.float64) for n in names}
    seen = {n: bytearray(N) for n in names}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t")
        require(next(rows, None) == header, f"{path} header")
        for row in rows:
            if len(row) != len(header):
                raise ValueError(f"{path}:{rows.line_num} row width")
            label, tick = row[0], int(row[1])
            if label not in data or not 0 <= tick < N or seen[label][tick]:
                raise ValueError(f"{path}:{rows.line_num} unexpected or repeated sample")
            seen[label][tick] = 1
            data[label][tick] = row[2:6]
    for label, x in data.items():
        require(all(seen[label]) and np.isfinite(x).all(), f"{path} {label} incomplete")
        require(np.isin(x[:, 3], (0, 1)).all(), f"{path} {label} nonbinary output")
    return data


def calibration(path, size):
    rows = path.read_text(encoding="utf-8-sig").splitlines()
    require(len(rows) == 1, f"{path} expected one row")
    row = tuple(map(float, rows[0].split("\t")))
    require(len(row) == size and np.isfinite(row).all(), f"{path} invalid calibration")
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


def audit(folder, sweep):
    key = folder.name
    i = int(key[1:])
    baseline = BASELINE / key
    for filename in ("design.txt", "paths.tsv"):
        require((folder/filename).read_bytes() == (baseline/filename).read_bytes(),
                f"geometry changed in {filename}")
    paths = read_paths(folder / "paths.tsv")
    design = (folder/"design.txt").read_text().split()
    require(design[:6] == ["U05V1", key[0], "2", "12", "73", "6"]
            and list(map(int, design[6:])) == [v for p in paths for v in p], "design vs paths")
    levels, legacy, refs, moved = stimuli(i)
    archive = traces(baseline/"trace.tsv", legacy | {"pulse"} | {"fire"+k for k in refs}, True)
    stored = calibration(folder/"threshold.tsv", 6)
    require(stored[:3] == calibration(baseline/"threshold.tsv", 3), "changed K0 calibration")
    admitted = [stored[j] != 1 for j in (2, 5)]
    require(admitted[0], "U05 baseline was admitted")
    require(sweep["admitted"][key] == admitted, "sweep admission")
    require(set(sweep["native"][key]) == moved, "sweep coverage")
    tests = refs | moved
    fired = {f"k{k}_{n}": n for k in (0, 1) if admitted[k] for n in tests}
    data = traces(folder/"trace.tsv", set(levels) | set(fired))
    for n in legacy:
        require(data[n].tobytes() == archive[n].tobytes(), f"baseline changed at {n}")
    for n in refs:
        require(data["k0_"+n].tobytes() == archive["fire"+n].tobytes(), f"K0 changed at {n}")

    projected = {}
    max_error = 0.0
    for n, x in data.items():
        signals = levels[fired.get(n, n)]
        require(np.array_equal(x[:, :2], signals.T), f"{n} input levels")
        if n in fired:
            continue
        require(not x[:, 3].any() and x[:, 2].max() < 1, f"{n} not subthreshold")
        expected, _ = predict(paths, {12: signals[0].tobytes(), 73: signals[1].tobytes()})
        error = float(np.max(np.abs(expected - x[:, 2])))
        require(error <= TOL, f"{n} equation mismatch {error}")
        max_error = max(max_error, error)
        projected[n] = expected

    own = data[f"refP{i}"][:, 2]
    high = float(own[520:1021].max())
    low0 = float(max(own[:520].max(), own[1021:].max(),
                     *(data[k][:, 2].max() for k in ("quiet", "lineA", "lineB"))))
    low1 = float(max(low0, *(data[f"drop{j}"][:, 2].max() for j in range(1, 7))))
    thresholds = (cut(low0, high), cut(low1, high))
    require(stored == (low0, high, thresholds[0], low1, high, thresholds[1]),
            f"calibration mismatch at {stored}")
    require(thresholds[1] >= thresholds[0], "threshold decreased")

    silent = 0
    for n in sorted(tests):
        ticks = []
        for k, threshold in enumerate(thresholds):
            if not admitted[k]:
                ticks.append(None)
                continue
            output = data[f"k{k}_{n}"][:, 3]
            tick = first(output == 1)
            measured = first(data[n][:, 2] >= threshold)
            predicted = first(projected[n] >= threshold)
            require(tick == measured == predicted,
                    f"K{k} {n} first response {tick}, measured {measured}, calculated {predicted}")
            ticks.append(tick)
            silent += int(tick is None)
        if ticks[1] is not None:
            require(ticks[0] is not None and ticks[1] >= ticks[0], f"{n} new or earlier crossing")
        if n in moved:
            require(sweep["native"][key][n] == ticks, f"{n} sweep vs native {ticks}")
    return dict(admitted=admitted, checked_trials=len(levels), checked_ticks=N*len(levels),
                max_abs_error=max_error, legacy_subthreshold=len(legacy), legacy_firing=len(refs),
                first_checked=len(fired), silent=silent, sweep_checked=len(moved)*sum(admitted))


def main(root):
    sweep = json.loads((root/"sweep.json").read_text())
    require(set(sweep["admitted"]) == set(sweep["native"]) == set(IDS), "sweep models")
    models = {}
    for key in IDS:
        try:
            models[key] = audit(root/key, sweep)
        except (OSError, KeyError, ValueError, TypeError, IndexError, csv.Error) as exc:
            raise ValueError(f"{key}: {exc}") from exc
    totals = {k: sum(row[k] for row in models.values()) for k in
              ("checked_trials", "checked_ticks", "legacy_subthreshold", "legacy_firing",
               "first_checked", "silent", "sweep_checked")}
    totals.update(ok=True, checked_models=len(models),
                  max_abs_error=max(row["max_abs_error"] for row in models.values()))
    with (root/"audit.json").open("x", encoding="utf-8") as out:
        json.dump(dict(totals, models=models), out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
