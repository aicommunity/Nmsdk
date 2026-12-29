"""Verify U05.05 relay compensation independently of the learner's fit decisions."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[var] = "1"

import numpy as np

from equations import TOL, predict, read_paths
from stem import active


N = 1600
ADDR = (12, 73)
CYCLES = ((120, 320, 220, 420), (168, 378, 268, 438),
          (104, 301, 191, 477), (139, 352, 229, 459))
GAINS = {"R12": 1.2, "R16": 1.6}
HEADER = b"trial\ttick\ta\tb\tsa\tsb\tv\tout"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def own_trace(folder, label):
    prefix = label.encode("ascii") + b"\t"
    with (folder/"trace.tsv").open("rb") as f:
        require(f.readline().rstrip() == HEADER, f"{folder.name} header")
        return b"".join(row for row in f if row.startswith(prefix))


def decode(raw, label):
    rows = raw.splitlines()
    require(len(rows) == N, f"{label} trace length")
    values = np.empty((N, 6), dtype=np.float64)
    for k, row in enumerate(rows):
        fields = row.split(b"\t")
        require(len(fields) == 8 and fields[0] == label.encode("ascii") and int(fields[1]) == k,
                f"{label} at {k}")
        values[k] = fields[2:]
    require(np.isfinite(values).all() and np.isin(values[:, :4], (0, 1)).all(),
            f"{label} nonfinite or nonbinary signal")
    require(values[:, 4].max() < 1 and not values[:, 5].any(), f"{label} not subthreshold")
    return values


def geometry(folder):
    paths = read_paths(folder/"paths.tsv")
    require(all(1 <= p.delay <= 641 for p in paths), f"{folder.name} relay range")
    design = (folder/"design.txt").read_text(encoding="utf-8-sig").split()
    require(design[:6] == ["U05W1", "W", "2", "12", "73", "6"] and
            list(map(int, design[6:])) == [v for path in paths for v in path],
            f"{folder.name} saved design vs paths")
    return paths


def verify_potential(x, paths):
    drives = {a: x[:, j+2].astype(np.uint8).tobytes() for j, a in enumerate(ADDR)}
    v, _ = predict(paths, drives)
    error = float(np.max(np.abs(v-x[:, 4])))
    require(error <= TOL, f"subthreshold potential error {error}")
    return error


def fronts(x):
    return np.flatnonzero(np.diff(x.astype(np.int8), prepend=0) == 1).tolist()


def demonstration(x, i, gain):
    panel, j = divmod(i-1, 4)
    c = CYCLES[panel]
    target = ([20, c[j], 520], [60, c[(j+1) % 4], 520])
    before, after = [], []
    for column, pulses in enumerate(target):
        raw = bytearray(N)
        for t in pulses:
            raw[t:t+20] = b"\x01" * 20
        require(x[:, column].astype(np.uint8).tobytes() == bytes(raw), "demonstration levels")
        predicted = active(bytes(raw), gain)
        require(x[:, column+2].astype(np.uint8).tobytes() == predicted, "stem levels")
        before.append(fronts(x[:, column]))
        after.append(fronts(x[:, column+2]))
    return before, after


def solve(before, after, paths):
    """Intersect the integer bounds on a single nonnegative arrival offset."""
    shifts = []
    for inputs, outputs in zip(before, after, strict=True):
        if len(inputs) != len(outputs):
            return "event_count", [], 0
        for j, (a, b) in enumerate(zip(inputs, outputs, strict=True)):
            if b < a or (j+1 < len(inputs) and b >= inputs[j+1]):
                return "association", [], 0
            shifts.append(b-a)
    unshifted = [p.delay-s for p, s in zip(paths, shifts, strict=True)]
    lower = max(0, 1-min(unshifted))
    upper = 641-max(unshifted)
    if lower > upper:
        return "relay_range", [], 0
    return None, shifts, lower


def check(root, code, i):
    folder = root/f"{code}{i:02d}"
    direct = root/f"D{i:02d}"
    shared = root/f"S{code[1:]}{i:02d}"
    label = f"refP{i}"
    old, new = geometry(direct), geometry(folder)
    require(geometry(shared) == old, "S paths differ from D")
    require([p[:4] for p in old] == [p[:4] for p in new], "non-relay properties changed")
    raw = (folder/"adapt.tsv").read_bytes()
    require(raw == own_trace(shared, label), "adaptation differs from S before adjustment")
    x = decode(raw, label)
    before, after = demonstration(x, i, GAINS[code])
    expected = [(addr, 520-t) for addr, pulses in zip(ADDR, before, strict=True) for t in pulses]
    require([(p.address, p.target_lag) for p in old] == expected, "path order vs demonstrated events")
    error = verify_potential(x, old)
    reason, shifts, offset = solve(before, after, old)
    decision = (folder/"alignment.tsv").read_text().splitlines()
    require(len(decision) == 1 and list(map(int, decision[0].split("\t"))) ==
            [int(reason is None), offset, *shifts], "native alignment decision")

    original = [p.delay for p in old]
    adjusted = [p.delay for p in new]
    delta = [b-a for a, b in zip(original, adjusted, strict=True)]
    arrivals = []
    other_equal = other_total = 0
    if reason is not None:
        require(old == new, "structure changed on refusal")
        require((folder/"threshold.tsv").read_text().split() == ["1", "0", "0", "1"],
                "refusal sentinel")
        require(not (folder/"trace.tsv").exists() and not (folder/"cold.tsv").exists(),
                "evaluated refused alignment")
    else:
        measured = decode(own_trace(folder, label), label)
        require(np.array_equal(measured[:, :4], x[:, :4]), "fitted input or stem changed")
        error = max(error, verify_potential(measured, new))
        for j, (p, q) in enumerate(zip(old, new, strict=True)):
            line, rank = divmod(j, 3)
            d, r = before[line][rank]+p.delay, after[line][rank]+q.delay
            require(q.delay == p.delay+offset-shifts[j] and r == d+offset and r < N,
                    f"assigned arrival on path {j+1}")
            arrivals.append([d, r])
            # A relay moves its entire train. Other events are not the fitted target.
            for h in range(3):
                if h != rank:
                    other_total += 1
                    other_equal += int(after[line][h]+q.delay == before[line][h]+p.delay+offset)
    return dict(admitted=reason is None, reason=reason, offset=offset, shifts=shifts,
                source=before, stem=after, arrivals=arrivals, other_equal=other_equal,
                other_total=other_total, direct=original, adjusted=adjusted, delta=delta,
                changed_paths=[j+1 for j, d in enumerate(delta) if d], max_abs_error=error)


def counts(values):
    return dict(sorted(Counter(values).items()))


def summary(models):
    rows = list(models.values())
    ok = [m for m in rows if m["admitted"]]
    edits = [d for m in ok for d in m["delta"]]
    added, removed = sum(max(0, d) for d in edits), sum(max(0, -d) for d in edits)
    return dict(attempted=len(rows), admitted=len(ok), refused=len(rows)-len(ok),
                changed=[k for k, m in models.items() if m["changed_paths"]],
                changed_models=sum(bool(m["changed_paths"]) for m in ok),
                changed_paths=sum(d != 0 for d in edits),
                changed_by_path=counts(j for m in ok for j in m["changed_paths"]),
                added=added, removed=removed, net=added-removed, edits=added+removed,
                direct_links=sum(sum(m["direct"]) for m in ok),
                adjusted_links=sum(sum(m["adjusted"]) for m in ok),
                offsets=counts(m["offset"] for m in ok),
                shifts=counts(s for m in ok for s in m["shifts"]),
                shifts_by_path=[counts(m["shifts"][j] for m in ok) for j in range(6)],
                delta_by_path=[counts(m["delta"][j] for m in ok) for j in range(6)],
                assigned_equal=sum(len(m["arrivals"]) for m in ok),
                other_equal=sum(m["other_equal"] for m in ok),
                other_total=sum(m["other_total"] for m in ok),
                checked_S=len(rows), extra_presentations=len(rows), extra_ticks=N*len(rows),
                max_abs_error=max(m["max_abs_error"] for m in rows))


def main(root):
    models, groups = {}, {}
    for code in GAINS:
        group = {}
        for i in range(1, 17):
            key = f"{code}{i:02d}"
            try:
                group[key] = check(root, code, i)
            except Exception as exc:
                raise ValueError(f"{key}: {exc}") from exc
        groups[code] = summary(group)
        models.update(group)
    totals = summary(models)
    report = dict(ok=True, totals=totals, groups=groups, models=models,
                  notes=["Paths 1..3 on address 12, 4..6 on address 73, in input onset order.",
                         "Admission concerns alignment, independently of threshold calibration.",
                         "Arrivals are [direct, fitted] ticks at the assigned relay output.",
                         "Shifts are stem latencies. Delta is fitted minus direct relay count.",
                         "Resource totals compare accepted pairs. Each attempt costs one demonstration."])
    with (root/"alignment.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    for name, row in [*groups.items(), ("all", totals)]:
        print(name, "admitted", row["admitted"], "refused", row["refused"],
              "changed", row["changed_models"], "paths", row["changed_paths"],
              "added", row["added"], "removed", row["removed"], "offsets", row["offsets"],
              "shifts", row["shifts"], "assigned", row["assigned_equal"],
              "other", row["other_equal"], "/", row["other_total"], "max error", row["max_abs_error"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
