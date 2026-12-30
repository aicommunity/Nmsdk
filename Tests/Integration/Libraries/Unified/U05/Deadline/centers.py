"""U05.12. Lexicographic costs on the U05.11 integer grid, user-X99.

Run python3 tools/centers.py in U05-12 after replay.py domain. A width s
constrains the common shift only. This calculation has no firing deadline.
"""
import json
from pathlib import Path

import numpy as np

from settings import centers
from window_centers import compare, histogram, integer, longest, replay, require, total


HERE = Path("domain")
WIDTHS = (0, 1, 20)
SAMPLES = ("A00", "N20", "M20")


def intervals(z, start, clock, width):
    """Constrain the full intervals of minimizers before breaking ties."""
    low = np.maximum(0, (z - start + 1).max(axis=1))
    high = np.minimum(low + width, (z - start + 641).min(axis=1))
    require((low <= high).all(), "empty structural interval")
    ordered = np.sort(z, axis=1)
    m = z.shape[1]
    el = np.clip(ordered[:, (m - 1) // 2], low, high)
    er = np.clip(ordered[:, m // 2], low, high)
    ends = np.minimum(clock, ordered[:, 0]) + np.maximum(clock, ordered[:, -1])
    tl = np.clip(ends // 2, low, high)
    tr = np.clip((ends + 1) // 2, low, high)
    # Project the first minimizer of the secondary cost onto the interval
    # minimizing the primary cost. This also handles two disjoint intervals.
    h = dict(A=low, E=el, T=tl, N=np.clip(el, tl, tr), M=np.clip(tl, el, er))
    return h, dict(E=(el, er), T=(tl, tr)), high


def exhaustive(start, clock, target, h_min):
    """Use actual terminal geometries in increasing h, retaining exact ties."""
    best = {}
    for extra in range(max(WIDTHS) + 1):
        final = target + extra
        h = h_min + extra
        valid = ((final >= 1) & (final <= 641)).all(axis=1)
        change = final - start
        edits = total(change)
        steps = 3 + np.maximum(longest(change), np.abs(h - clock))
        if not extra:
            require(valid.all() and ((h == 0) | (final.min(axis=1) == 1)).all(),
                    "archived minimum geometry")
        for rule, primary, secondary in (("T", steps, None), ("E", edits, None),
                                         ("N", steps, edits), ("M", edits, steps)):
            if not extra:
                best[rule] = (h.copy(), primary.copy(), None if secondary is None else secondary.copy())
                continue
            offset, first, second = best[rule]
            take = primary < first
            if secondary is not None:
                take |= (primary == first) & (secondary < second)
            take &= valid
            offset[take] = h[take]
            first[take] = primary[take]
            if secondary is not None:
                second[take] = secondary[take]
        if extra in WIDTHS:
            yield extra, {rule: row[0].copy() for rule, row in best.items()}


def summarize(metrics, ranges, high, x, y, z, start, c0):
    ha, _, _ = metrics["A"]
    he, se, ee = metrics["E"]
    ht, st, et = metrics["T"]
    hn, sn, en = metrics["N"]
    hm, sm, em = metrics["M"]
    el, er = ranges["E"]
    tl, tr = ranges["T"]
    conflict = np.maximum(el, tl) > np.minimum(er, tr)
    require(np.array_equal(sn, st) and np.array_equal(em, ee), "primary cost")
    require((en <= et).all() and (sm <= se).all(), "secondary cost")
    require(np.array_equal(conflict, hn != hm) and np.array_equal(conflict, sn < sm)
            and np.array_equal(conflict, em < en), "conflict criteria")
    require(np.array_equal(hn != ht, en < et) and np.array_equal(hm != he, sm < se),
            "strict tie-breaking gain")
    require((hn >= ht).all() and (hm >= he).all(), "leftmost primary optimum")
    result = dict(cases=len(ha), feasible_count=histogram(high - ha + 1),
                  distinct_single_optima=int((he != ht).sum()),
                  resolved_by_tie_break=int(((he != ht) & ~conflict).sum()),
                  jointly_optimal=int((~conflict).sum()), conflicts=int(conflict.sum()),
                  fraction_conflicts=float(conflict.mean()),
                  N_vs_T_edits=compare(en, et), M_vs_E_steps=compare(sm, se),
                  N_saved_edits=int((et - en).sum()), M_saved_steps=int((se - sm).sum()),
                  N_extra_links_vs_T=int((hn - ht).sum() * start.shape[1]),
                  M_extra_links_vs_E=int((hm - he).sum() * start.shape[1]),
                  N_vs_M_steps=compare(sn, sm), N_vs_M_edits=compare(en, em),
                  extra_edits_at_min_steps=histogram(en - em),
                  extra_steps_at_min_edits=histogram(sm - sn))
    categories = dict(N_improves_T=(en < et), M_improves_E=(sm < se),
                      common_after_tie_break=(he != ht) & ~conflict,
                      N_earlier=hn < hm, M_earlier=hm < hn)
    examples = {}
    for name, mask in categories.items():
        if not mask.any():
            continue
        gain = {"N_improves_T": et-en, "M_improves_E": se-sm}.get(name, en-em+sm-sn)
        ix = np.flatnonzero(mask)
        i = ix[np.lexsort((y[ix], x[ix], -gain[ix]))[0]]
        example = dict(x=int(x[i]), y=int(y[i]), initial_offset=int(c0[i]),
                       z=z[i].tolist(), start=start[i].tolist(), conflict=bool(conflict[i]),
                       feasible=[int(ha[i]), int(high[i])],
                       optima={k: [int(a[i]), int(b[i])] for k, (a, b) in ranges.items()})
        for rule, (h, steps, edits) in metrics.items():
            example[rule] = dict(offset=int(h[i]), steps=int(steps[i]), edits=int(edits[i]))
        examples[name] = example
    result["examples"] = examples
    return result


def direction(to, src, geometry, base, x, y, previous, reference, arrays):
    _, c0, start = geometry[src]
    delta, h_min, target = geometry[to]
    z = delta + start - base
    samples = []
    for i in range(1, 29):
        px, py = centers(i)[i]
        idx, = np.flatnonzero((x == px) & (y == py))
        samples.append((idx, reference["models"][f"T{to}{i:02d}"]))
    result = dict(samples=len(samples), windows={})
    for width, brute in exhaustive(start, c0, target, h_min):
        suffix = f"{width:02d}"
        shifts, minima, high = intervals(z, start, c0, width)
        require(np.array_equal(shifts["A"], h_min), "minimum shift")
        metrics = {}
        for policy, h in shifts.items():
            if policy == "A" and width:
                metrics["A"] = baseline
                continue
            rule = policy + suffix
            if policy != "A":
                require(np.array_equal(h, brute[policy]), "enumeration " + rule)
            final, stats, used, edits = replay(start, c0, base, delta, h)
            metrics[policy] = h, used, edits
            if policy == "A":
                baseline = metrics[policy]
            if rule in SAMPLES:
                for idx, records in samples:
                    row = records[rule]
                    require(row["offset"] == h[idx] and row["final"] == final[idx].tolist()
                            and row["demonstrations"] == used[idx] and row["edits"] == edits[idx],
                            f"sample {to} {rule} {idx}")
            for field, a in zip(("offset", "steps", "edits"), metrics[policy], strict=True):
                arrays[rule+to+field] = a
                if policy in ("A", "E", "T"):
                    prior = rule if width else "A00"
                    require(np.array_equal(a, previous[prior+to+field]), f"U05.11 {to} {rule} {field}")
            stats.update(extra_offset=histogram(h - h_min), extra_links=int((final - target).sum()))
            result[rule] = stats
        summary = summarize(metrics, minima, high, x, y, z, start, c0)
        result["windows"][suffix] = summary
        print(to, suffix, {k: v for k, v in summary.items() if k != "examples"})
    return result


def main():
    reference = json.loads((HERE/"replay.json").read_text())
    require(reference["ok"] and len(reference["models"]) == 56, "integer replay")
    n = 419 * 379
    report = {}
    with np.load("../U05-07/domain/domain.npz", allow_pickle=False) as scan, \
            np.load("../U05-11/domain/centers.npz", allow_pickle=False) as previous:
        x, y = (integer(scan, name, (n,)) for name in ("x", "y"))
        base = integer(scan, "initial", (n, 6))
        require(x.min() == 61 and x.max() == 479 and y.min() == 101 and y.max() == 479
                and len(np.unique((x - 61) * 379 + y - 101)) == n
                and np.array_equal(x, previous["x"]) and np.array_equal(y, previous["y"]),
                "center grid")
        require(base.min() >= 1 and base.max() <= 641, "direct lengths")
        arrays = dict(x=x, y=y)
        geometry = {}
        for gain in ("12", "16"):
            delta = integer(scan, "shifts"+gain, (n, 6))
            c = integer(scan, "offset"+gain, (n,))
            b = base + c[:, None] - delta
            require(b.min() >= 1 and b.max() <= 641, "saved lengths " + gain)
            geometry[gain] = delta, c, b
        for to, src in (("12", "16"), ("16", "12")):
            report[to] = direction(to, src, geometry, base, x, y, previous, reference, arrays)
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
