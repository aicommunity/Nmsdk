"""U05.11. Stationary transitions on the full integer center grid, user-X99.

Run python3 tools/centers.py in U05-11 after the integer replay. No threshold
or output timing is inferred from this additional calculation.
"""
import json
from pathlib import Path

import numpy as np

from settings import centers


HERE = Path("domain")
RULES = ("A00", "E01", "T01", "E20", "T20")
BUDGET = 40


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(data, key, shape):
    # Promote before any subtraction, including differences of saved unsigned delays.
    a = data[key]
    require(a.shape == shape and a.dtype.kind in "iu" and
            a.min() >= 0 and a.max() <= 1600, key + " range or shape")
    return a.astype(np.int64)


def total(a):
    return np.abs(a).sum(axis=1)


def longest(a):
    return np.abs(a).max(axis=1)


def histogram(a):
    values, freq = np.unique(a, return_counts=True)
    return {str(k): int(n) for k, n in zip(values, freq, strict=True)}


def compare(a, ref):
    d = a - ref
    return dict(less=int((d < 0).sum()), equal=int((d == 0).sum()), more=int((d > 0).sum()),
                difference=int(d.sum()), minimum=int(d.min()), maximum=int(d.max()))


def choose(start, clock, z):
    # Only observations before the first edit enter these three decisions.
    lower = np.maximum(0, (z - start + 1).max(axis=1))
    upper = (z - start + 641).min(axis=1)
    require((lower <= upper).all(), "empty structural interval")
    median = np.sort(z, axis=1)[:, (z.shape[1]-1)//2]
    lo = np.minimum(clock, z.min(axis=1))
    hi = np.maximum(clock, z.max(axis=1))
    midpoint = (lo + hi) // 2
    result = {"A00": lower}
    for width in (1, 20):
        bound = np.minimum(lower + width, upper)
        result[f"E{width:02d}"] = np.clip(median, lower, bound)
        result[f"T{width:02d}"] = np.clip(midpoint, lower, bound)
    return result


def enumerate_offsets(start, clock, target, h_min, decisions):
    # Independent reference: start with the archived minimum geometry at
    # the new gain, add links uniformly, and test every candidate in order.
    require(np.array_equal(h_min, decisions["A00"]) and
            ((h_min == 0) | (target.min(axis=1) == 1)).all(), "minimum shift")
    best_cost = {k: np.full_like(clock, np.iinfo(np.int64).max) for k in "ET"}
    best_h = {k: np.full_like(clock, -1) for k in "ET"}
    counts = np.zeros_like(clock)
    for extra in range(21):
        candidate = target + extra
        h = h_min + extra
        valid = ((candidate >= 1) & (candidate <= 641)).all(axis=1)
        counts += valid
        change = candidate - start
        costs = dict(E=total(change), T=np.maximum(np.abs(h - clock), longest(change)))
        for policy, cost in costs.items():
            # Strict improvement retains the earliest of all equal optima.
            better = valid & (cost < best_cost[policy])
            best_cost[policy][better] = cost[better]
            best_h[policy][better] = h[better]
            if extra in (1, 20):
                rule = f"{policy}{extra:02d}"
                require(np.array_equal(decisions[rule], best_h[policy]), "enumeration " + rule)
    return counts


def replay(start, c0, base, delta, h):
    # The two unchanged probes use presentations 1 and 2. At presentation
    # 3 the command h is available, even when no edits are necessary.
    b, c = start.copy(), c0.copy()
    used = np.zeros_like(c)
    added, removed = np.zeros_like(c), np.zeros_like(c)
    steady = np.ones_like(b, dtype=bool)
    retained = b.copy()
    for t in range(3, BUDGET + 1):
        observed = delta + b - base
        aligned = (c == h) & (observed == c[:, None]).all(axis=1)
        used[(used == 0) & aligned] = t
        if used.all():
            break
        require(t < BUDGET, "unconfirmed at budget")
        db = np.sign(h[:, None] - observed)
        dc = np.sign(h - c)
        require(not db[used != 0].any() and not dc[used != 0].any(), "edit after confirmation")
        b += db
        c += dc
        require(b.min() >= 1 and b.max() <= 641 and c.min() >= 0, "edit limit")
        steady &= db == 0
        retained = np.minimum(retained, b)
        added += (db > 0).sum(axis=1)
        removed += (db < 0).sum(axis=1)
    final = base + h[:, None] - delta
    change = final - start
    require(np.array_equal(c, h) and np.array_equal(b, final), "terminal geometry")
    require(np.array_equal(added + removed, total(change)) and
            np.array_equal(used, 3 + np.maximum(np.abs(h - c0), longest(change))), "cost bound")
    require(np.array_equal(retained, np.minimum(start, b)) and
            np.array_equal(steady, b == start), "monotone path edits")
    stats = dict(cases=len(c), confirmed=int((used > 0).sum()), steps=int(used.sum()),
                 max_steps=int(used.max()), edits=int((added + removed).sum()),
                 added=int(added.sum()), removed=int(removed.sum()),
                 starting_links=int(start.sum()), retained_links=int(retained.sum()),
                 final_links=int(b.sum()), untouched_paths=int(steady.sum()),
                 unmodified=int(steady.all(axis=1).sum()))
    return b, stats, used, added + removed


def contrasts(left, right, metrics, x, y, start, c0, z):
    a, b = metrics[left], metrics[right]
    he, de, ee = a
    ht, dt, et = b
    different = he != ht
    trade = ((de < dt) & (ee > et)) | ((de > dt) & (ee < et))
    result = dict(steps=compare(de, dt), edits=compare(ee, et),
                  shifts_different=int(different.sum()), fraction_different=float(different.mean()),
                  tradeoffs=int(trade.sum()), same_cost_different_shift=int(
                      (different & (de == dt) & (ee == et)).sum()))
    examples = {}
    masks = dict(tradeoff=trade, fewer_edits=(ee < et), fewer_steps=(de < dt),
                 more_edits=(ee > et), more_steps=(de > dt),
                 tied=different & (de == dt) & (ee == et))
    for name, mask in masks.items():
        if not mask.any():
            continue
        indices = np.flatnonzero(mask)
        # Report the largest combined cost difference, then smallest (x,y).
        size = np.abs(de[indices] - dt[indices]) + np.abs(ee[indices] - et[indices])
        i = indices[np.lexsort((y[indices], x[indices], -size))[0]]
        example = dict(x=int(x[i]), y=int(y[i]), initial_offset=int(c0[i]),
                       start=start[i].tolist(), z=z[i].tolist())
        for rule, (offset, steps, edits) in metrics.items():
            example[rule] = dict(offset=int(offset[i]), steps=int(steps[i]), edits=int(edits[i]))
        examples[name] = example
    result["examples"] = examples
    return result


def direction(to, src, geometry, base, x, y, previous, reference, arrays):
    _, c0, start = geometry[src]
    delta, h_min, target = geometry[to]
    z = delta + start - base
    decisions = choose(start, c0, z)
    counts = enumerate_offsets(start, c0, target, h_min, decisions)
    samples = []
    for i in range(1, 29):
        px, py = centers(i)[i]
        idx, = np.flatnonzero((x == px) & (y == py))
        samples.append((idx, reference["models"][f"T{to}{i:02d}"]))
    result = dict(feasible_candidates_20=histogram(counts), samples=len(samples))
    metrics = {}
    for rule in RULES:
        h = decisions[rule]
        final, stats, used, edits = replay(start, c0, base, delta, h)
        for idx, records in samples:
            row = records[rule]
            require(row["offset"] == h[idx] and row["optimal_offset"] == h_min[idx] and
                    row["extra_offset"] == h[idx] - h_min[idx] and row["start"] == start[idx].tolist()
                    and row["final"] == final[idx].tolist() and row["demonstrations"] == used[idx]
                    and row["edits"] == edits[idx], f"sample {to} {rule} {idx}")
        if rule == "A00":
            require(np.array_equal(used, previous["P"+to+"steps"]) and
                    np.array_equal(edits, previous["P"+to+"edits"]), "U05.10 P " + to)
        stats.update(extra_offset=histogram(h - h_min), extra_links=int((final - target).sum()))
        require(stats["extra_links"] == 6 * int((h - h_min).sum()), "common delay cost")
        result[rule] = stats
        metrics[rule] = h, used, edits
        for field, a in zip(("offset", "steps", "edits"), metrics[rule], strict=True):
            arrays[rule+to+field] = a
    result["comparisons"] = {}
    for left, right in (("E01", "A00"), ("T01", "A00"), ("E20", "A00"), ("T20", "A00"),
                        ("E01", "T01"), ("E20", "T20"), ("E20", "E01"), ("T20", "T01")):
        pair = left + "_minus_" + right
        diff = contrasts(left, right, metrics, x, y, start, c0, z)
        result["comparisons"][pair] = diff
        require(diff["edits" if left[0] == "E" else "steps"]["more"] == 0, pair)
        if right[0] == "T":
            require(diff["steps"]["less"] == 0, pair + " time")
    return result


def main():
    reference = json.loads((HERE/"replay.json").read_text())
    require(reference["ok"] and len(reference["models"]) == 56, "integer replay")
    report = {}
    n = 419 * 379
    with np.load("../U05-07/domain/domain.npz", allow_pickle=False) as scan, \
            np.load("../U05-10/domain/centers.npz", allow_pickle=False) as previous:
        x, y = (integer(scan, name, (n,)) for name in ("x", "y"))
        base = integer(scan, "initial", (n, 6))
        require(x.min() == 61 and x.max() == 479 and y.min() == 101 and y.max() == 479
                and len(np.unique((x - 61) * 379 + y - 101)) == n
                and np.array_equal(x, previous["x"]) and np.array_equal(y, previous["y"]),
                "center grid")
        require(base.min() >= 1 and base.max() <= 641, "direct lengths")
        # Each reference is the input onset (at most 520) plus the direct length.
        # Check the record bound for the entire widest interval before ignoring it.
        arrays = dict(x=x, y=y)
        geometry = {}
        for gain in ("12", "16"):
            delta = integer(scan, "shifts"+gain, (n, 6))
            c = integer(scan, "offset"+gain, (n,))
            require(520 + base.max() + c.max() + 20 < 1600, "record boundary " + gain)
            b = base + c[:, None] - delta
            require(b.min() >= 1 and b.max() <= 641, "saved lengths " + gain)
            geometry[gain] = delta, c, b
        for to, src in (("12", "16"), ("16", "12")):
            row = direction(to, src, geometry, base, x, y, previous, reference, arrays)
            report[to] = row
            for rule in RULES:
                print(to, rule, row[rule])
            for name, diff in row["comparisons"].items():
                print(to, name, {k: v for k, v in diff.items() if k != "examples"})
    with (HERE/"centers.npz").open("xb") as out:
        np.savez_compressed(out, **arrays)
    with np.load(HERE/"centers.npz", allow_pickle=False) as saved:
        require(set(saved.files) == set(arrays) and
                all(np.array_equal(a, saved[k]) for k, a in arrays.items()), "archive")
    with (HERE/"centers.json").open("x") as out:
        json.dump(dict(ok=True, samples=sum(r["samples"] for r in report.values()),
                       centers=n, directions=report), out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
