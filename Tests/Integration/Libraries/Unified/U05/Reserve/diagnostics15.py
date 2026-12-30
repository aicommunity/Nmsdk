"""U05.15, exploratory analysis after locking every decision.

Read only the 30 training/acceptance traces. No new threshold is selected,
no response map is used and no existing choice is modified.
"""
import json
from collections import Counter
from pathlib import Path

from check15 import (CALIBRATION, DESIGNS, IDS, PROBES, TOL, audit, bounds,
                     events, projection, read_paths, require, reserve)

ROOT = Path("work/series15")


def calculate(traces, keep):
    cuts = {name: bounds(rows, CALIBRATION) for name, rows in traces.items()}
    require(all(v[3] for v in cuts.values()), "diagnostic requires admitted calibration")
    gap = reserve(cuts["R00"])+TOL
    old = cuts["R00"][2]
    base = {p: float(traces["R00"][p][520:1021].max()) for p in keep}
    result = {}
    for d, (lower, upper, threshold, _) in cuts.items():
        w = traces[d]
        peak = {p: float(w[p][520:1021].max()) for p in keep}
        delta = {p: peak[p]-base[p] for p in keep}
        change = {p: delta[p]-(threshold-old) for p in keep}
        # m > m0+TOL and no early crossing impose strict bounds.
        # An on-time peak and the JP constraint impose inclusive upper bounds.
        low = max(lower+gap, max(float(w[p][:520].max()) for p in keep))
        ceiling = min(min(peak.values()), min(old+v+TOL for v in delta.values()))
        high = min(upper-gap, ceiling)
        result[d] = dict(low=low, high=high, width=high-low, possible=low<high,
                         initial=old, actual=threshold, upper_inclusive=ceiling<upper-gap,
                         threshold_change=threshold-old, peak=delta, excess=change)
    return result


def compare(key, model):
    keep = [p for i, p in enumerate(PROBES) if model["protect"] & (1 << i)]
    require(keep, key+" empty set, report separately")
    gain = int(key[1:3])/10
    source = events(int(key[3:]), True)
    direct, theory = {}, {}
    for d in DESIGNS:
        folder = ROOT/key/d
        paths = read_paths(folder/"paths.tsv")
        data = audit.read_traces(folder/"train.tsv", source, header=False)
        direct[d] = {p: rows[:, 4] for p, rows in data.items()}
        theory[d] = {p: projection(paths, gain, waves)[1] for p, waves in source.items()}
    results = calculate(direct, keep)
    reference = calculate(theory, keep)
    worst = 0.
    for d, row in results.items():
        other = reference[d]
        require(row["possible"] == other["possible"] and
                row["upper_inclusive"] == other["upper_inclusive"], (key, d, "bounds"))
        differences = [abs(row[k]-other[k]) for k in ("low", "high", "initial", "actual")]
        differences.extend(abs(row[k][p]-other[k][p]) for k in ("peak", "excess") for p in keep)
        worst = max(worst, *differences)
        require(abs(row["actual"]-model["scores"][d]["threshold"]) <= TOL and
                worst <= TOL, (key, d, worst))
    return results, worst


def summarize(rows):
    result = {}
    for d in DESIGNS:
        entries = [v[d] for v in rows.values()]
        report = dict(cases=len(entries), possible=sum(v["possible"] for v in entries),
                      below_initial=sum(v["high"] < v["initial"] for v in entries),
                      below_actual=sum(v["high"] < v["actual"] for v in entries),
                      min_width=min(v["width"] for v in entries),
                      max_width=max(v["width"] for v in entries))
        if d != "R00":
            for metric in ("peak", "excess"):
                values = [v[metric] for v in entries]
                report[metric] = dict(
                    min_corner=dict(Counter(min(v, key=v.get)[2:] for v in values)),
                    max_corner=dict(Counter(max(v, key=v.get)[2:] for v in values)),
                    both_signs=sum(min(v.values()) < -TOL and max(v.values()) > TOL
                                   for v in values))
        result[d] = report
    return result


def main():
    fit = json.loads((ROOT/"train.json").read_text())
    require(fit["ok"] and set(fit["models"]) == set(IDS), "training coverage")
    rows, error = {}, 0.
    for key in IDS:
        rows[key], value = compare(key, fit["models"][key])
        error = max(error, value)
    summary = {s: summarize({k: v for k, v in rows.items()
                             if s == "all" or (int(k[3:]) < 37) == (s == "old")})
               for s in ("all", "old", "new")}
    with (ROOT/"diagnostics15.json").open("x") as f:
        json.dump(dict(ok=True, max_error=error, summary=summary, models=rows),
                  f, indent=2, allow_nan=False)
        f.write("\n")
    print("DIAGNOSTICS_PASS", error, summary["all"])


if __name__ == "__main__":
    main()
