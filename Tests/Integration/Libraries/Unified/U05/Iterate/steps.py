"""Reconstruct contact arrivals, all relay edits and their costs on user-X99."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from settings import configure

configure()
import audit
import numpy as np
from equations import TOL, predict
from stem import active


N = 1600
ADDR = (12, 73)
CYCLES = ((104, 301, 191, 477), (101, 284, 186, 479), (132, 363, 242, 458))
NAMES = ("old", "new01", "new02")
CODES = ("R12", "R16", "I12", "I16", "P12", "P16")
GAINS = {"12": 1.2, "16": 1.6}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def rows(path, width):
    with path.open(encoding="utf-8-sig", newline="") as src:
        result = [list(map(int, row)) for row in csv.reader(src, delimiter="\t")]
    require(result and all(len(row) == width for row in result), f"{path} expected {width} fields")
    return result


def onsets(level):
    return np.flatnonzero(np.diff(level.astype(np.int8), prepend=0) == 1).tolist()


def target(i):
    panel, pos = divmod(i-1, 4)
    cycle = CYCLES[panel]
    return [20, cycle[pos], 520, 60, cycle[(pos+1) % 4], 520]


def delays(paths):
    return [p.delay for p in paths]


def plus(a, b):
    return [x+y for x, y in zip(a, b, strict=True)]


def difference(a, b):
    return [x-y for x, y in zip(a, b, strict=True)]


def distance(a, b):
    return sum(map(abs, difference(a, b)))


def verify_trial(name, matrix, before, gain, old, current):
    """Reconstruct both physical lines and verify the full potential from rest."""
    drives, after = {}, []
    for j, address in enumerate(ADDR):
        x = matrix[:, j]
        y = matrix[:, j+2]
        raw = bytearray(N)
        expected = before[3*j:3*j+3]
        for t in expected:
            raw[t:t+20] = b"\x01" * 20
        require(np.array_equal(x, np.frombuffer(raw, dtype=np.uint8)) and onsets(x) == expected,
                f"{name} address {address} input")
        drives[address] = active(bytes(raw), gain)
        require(np.array_equal(y, np.frombuffer(drives[address], dtype=np.uint8)),
                f"{name} address {address} segment")
        observed = onsets(y)
        require(len(observed) == 3 and all(a <= b < c for a, b, c in
                zip(expected, observed, expected[1:]+[N], strict=True)),
                f"{name} address {address} unresolved events {observed}")
        after.extend(observed)
    require(not matrix[:, 5].any() and matrix[:, 4].max() < 1, f"{name} not subthreshold")
    require(all(1 <= d <= 641 for d in current), f"{name} delay range")
    geometry = [p._replace(delay=d) for p, d in zip(old, current, strict=True)]
    v, _ = predict(geometry, drives)
    error = float(np.max(np.abs(matrix[:, 4] - v)))
    require(error <= TOL, f"{name} potential mismatch {error}")
    return after, error


def cold(folder, i, gain, paths):
    label = f"refP{i}"
    data = audit.read_traces(folder/"cold.tsv", {label}, header=False)
    return verify_trial(label, data[label], target(i), gain, paths, delays(paths))


def direct(root, i):
    folder = root/f"D{i:02d}"
    paths = audit.check_paths(folder, i)
    before = target(i)
    require([(p.address, p.target_lag) for p in paths] ==
            [(ADDR[j//3], 520-t) for j, t in enumerate(before)], "D path attachment")
    after, error = cold(folder, i, 0., paths)
    ref = plus(before, delays(paths))
    require(before == after and rows(folder/"reference.tsv", 6) == [ref], f"D reference {ref}")
    return paths, ref, dict(panel=NAMES[(i-1)//4], source=before, relays=delays(paths),
                            reference=ref, max_abs_error=error)


def analytical(ref, after):
    # For each path: 1 <= reference + c - output_onset <= 641.
    base = difference(ref, after)
    lower, upper = max(0, 1-min(base)), 641-max(base)
    require(lower <= upper, f"no feasible offset in [{lower},{upper}]")
    return lower, [b+lower for b in base]


def check_iterations(folder, before, gain, old, ref):
    steps = rows(folder/"steps.tsv", 22)
    require(1 <= len(steps) <= 40, "iteration budget")
    labels = [f"iter{n:02d}" for n in range(1, len(steps)+1)]
    traces = audit.read_traces(folder/"iterations.tsv", labels, header=False)
    current, offset = delays(old), 0
    states, errors, after = [], [], None
    for n, (name, row) in enumerate(zip(labels, steps, strict=True), 1):
        observed, error = verify_trial(name, traces[name], before, gain, old, current)
        errors.append(error)
        require(after is None or observed == after, f"{name} changing segment onsets")
        after = observed
        contacts = plus(current, observed)
        residual = [a-t-offset for a, t in zip(contacts, ref, strict=True)]
        done = not any(residual)
        # A late path at the shortest possible delay forces everyone to wait one tick.
        blocked = any(d == 1 and e > 0 for d, e in zip(current, residual, strict=True))
        following = offset + int(blocked)
        new = []
        for d, arrival, desired in zip(current, contacts, ref, strict=True):
            change = (arrival < desired+following) - (arrival > desired+following)
            require(d+change <= 641, f"{name} relay budget exceeded")
            new.append(max(1, d+change))
        expected = [n, offset, following, int(done), *current, *contacts, *new]
        require(row == expected, f"{name} recorded {row}, expected {expected}")
        require(done == (n == len(steps)), f"{name} wrong stopping decision")
        states.append(dict(step=n, offset=offset, next_offset=following, done=done,
                           before=current, contacts=contacts, residual=residual, after=new,
                           max_abs_error=error))
        current, offset = new, following
    return after, current, offset, states, max(errors)


def check_reference(folder, i, before, gain, old, ref):
    label = f"refP{i}"
    x = audit.read_traces(folder/"adapt.tsv", {label}, header=False)[label]
    after, error = verify_trial(label, x, before, gain, old, delays(old))
    offset, final = analytical(ref, after)
    expected = [1, offset, *difference(after, before)]
    require(rows(folder/"alignment.tsv", 8) == [expected], f"expected alignment {expected}")
    return after, final, offset, [], error


def costs(history, start, final, goal):
    additions, removals, reverse = [0]*6, [0]*6, [0]*6
    direction, switches = [0]*6, [0]*6
    updates = [s["after"] for s in history] if history else [final]
    prev = start
    for new in updates:
        for j, (a, b, g) in enumerate(zip(prev, new, goal, strict=True)):
            additions[j] += max(b-a, 0)
            removals[j] += max(a-b, 0)
            if a != b:
                switches[j] += int(direction[j]*(b-a) < 0)
                direction[j] = b-a
            # A unit move away from the closed-form solution needs an inverse move later.
            reverse[j] += (abs(b-a) + abs(b-g) - abs(a-g)) // 2
        prev = new
    require(prev == final, "terminal edit state")
    added, removed = sum(additions), sum(removals)
    edits, shortest = added+removed, distance(goal, start)
    require(edits + distance(goal, final) == shortest + 2*sum(reverse), "edit identity")
    return dict(added=added, removed=removed, edits=edits, shortest_edits=shortest,
                reverse_edits=sum(reverse), excess_edits=edits-shortest,
                direction_changes=sum(switches), changes_by_path=switches,
                direct_links=sum(start), final_links=sum(final), distance_to_R=distance(final, goal),
                added_by_path=additions, removed_by_path=removals, reverse_by_path=reverse)


def check_model(root, code, i, old, ref):
    folder = root/f"{code}{i:02d}"
    before, gain = target(i), GAINS[code[-2:]]
    if code.startswith("R"):
        result = check_reference(folder, i, before, gain, old, ref)
    else:
        result = check_iterations(folder, before, gain, old, ref)
    after, final, offset, history, error = result
    optimal, goal = analytical(ref, after)
    saved = audit.check_paths(folder, i)
    require([p[:4] for p in old] == [p[:4] for p in saved], "non-relay properties changed")
    require(final == delays(saved), f"saved {delays(saved)} vs last decision {final}")
    restored, cold_error = cold(folder, i, gain, saved)
    arrivals = plus(restored, final)
    converged = restored == after and all(a == b+offset for a, b in zip(arrivals, ref, strict=True))
    n = len(history) if history else 1
    return dict(panel=NAMES[(i-1)//4], gain=gain, source=before, stem=after,
                shifts=difference(after, before), direct=delays(old), final=final,
                offset=offset, optimal_offset=optimal, goal=goal, arrivals=arrivals,
                converged=converged, minimal=goal == final and offset == optimal,
                demonstrations=n, ticks=N*n, history=history, max_abs_error=max(error, cold_error),
                **costs(history, delays(old), final, goal))


def summary(rows):
    totals = {k: sum(m[k] for m in rows) for k in (
        "converged", "minimal", "demonstrations", "ticks", "added", "removed", "edits",
        "shortest_edits", "reverse_edits", "excess_edits", "direction_changes",
        "direct_links", "final_links", "distance_to_R")}
    totals.update(attempted=len(rows), histogram=dict(sorted(Counter(m["demonstrations"] for m in rows).items())),
                  max_abs_error=max((m["max_abs_error"] for m in rows), default=None))
    return totals


def compare(root, models, errors):
    comparisons = {}
    for gain in GAINS:
        for i in range(1, 13):
            keys = [f"{c}{gain}{i:02d}" for c in "RIP"]
            if not all(k in models for k in keys):
                continue
            r, it, private = [models[k] for k in keys]
            row = dict(equal_geometry=r["final"] == it["final"] == private["final"],
                       equal_offset=r["offset"] == it["offset"] == private["offset"],
                       equal_stem=r["stem"] == it["stem"] == private["stem"],
                       equal_updates=all(it[k] == private[k] for k in ("demonstrations", "edits", "reverse_edits")))
            for name in ("paths.tsv", "threshold.tsv", "cold.tsv"):
                samples = [(root/k/name).read_bytes() for k in keys]
                row["equal_"+Path(name).stem] = samples[0] == samples[1] == samples[2]
            for name in ("steps.tsv", "iterations.tsv"):
                row["equal_"+Path(name).stem] = ((root/keys[1]/name).read_bytes() ==
                                                 (root/keys[2]/name).read_bytes())
            comparisons[keys[0]] = row
            if not all(row.values()):
                errors[keys[0]+" comparison"] = [k for k, v in row.items() if not v]
    return comparisons


def main(root):
    dest = root/"steps.json"
    require(not dest.exists(), f"destination exists: {dest}")
    references, models, errors = {}, {}, {}
    for i in range(1, 13):
        try:
            old, ref, references[f"D{i:02d}"] = direct(root, i)
        except Exception as exc:
            errors[f"D{i:02d}"] = str(exc)
            continue
        for code in CODES:
            key = f"{code}{i:02d}"
            try:
                row = models[key] = check_model(root, code, i, old, ref)
                if not row["converged"] or not row["minimal"]:
                    errors[key] = "not at the minimum feasible common shift"
            except Exception as exc:
                errors[key] = str(exc)
    try:
        comparisons = compare(root, models, errors)
    except Exception as exc:
        errors["comparison"] = str(exc)
        comparisons = {}
    groups, panels = {}, {}
    for code in CODES:
        records = [row for key, row in models.items() if key[:-2] == code]
        groups[code] = summary(records)
        panels[code] = {p: summary([m for m in records if m["panel"] == p]) for p in NAMES}
        print(code, groups[code])
    totals = summary(list(models.values()))
    ok = not errors and len(references) == 12 and len(models) == 72 and len(comparisons) == 24
    report = dict(ok=ok, errors=errors, groups=groups, panels=panels, totals=totals,
                  references=references, models=models, comparisons=comparisons,
                  notes=["Demonstrations count one R adaptation or every I/P trial including final confirmation.",
                         "Direct growth, threshold calibration, evaluation and cold replay are excluded from this cost.",
                         "One edit changes one relay count by one link. Reverse edits count moves away from R.",
                         "Path indices in arrays follow event order on address 12, then address 73."])
    with dest.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print("totals", totals, "comparisons", len(comparisons), "errors", errors)
    require(ok, f"step audit failed, see {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
