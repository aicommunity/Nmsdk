"""Descriptive diagnostics only. Do not select or refit thresholds from these controls."""
from pathlib import Path
import json
import sys
import numpy as np
from sweep import (ADDRESSES, BASE, BRANCHES, OWN, TICKS, TOL, allowed, line_table,
                   panel, read_paths, read_thresholds, require)


def profile(root, name, pairs, distance, index):
    paths = read_paths(BASE/name/"paths.tsv")
    th = read_thresholds(root/name/"threshold.tsv")[1]
    lo, hi, _ = np.loadtxt(root/name/"threshold.tsv").reshape((2, 3))[1]
    table = [line_table(a, paths) for a in ADDRESSES]
    offset = np.array([allowed(a).start for a in ADDRESSES])
    def wave(coords):
        x, y = (np.asarray(coords)-offset).T
        return (table[0][x] + table[1][y])/BRANCHES
    # Positive group = prototype and movements <=5 of only one middle front.
    # Negative group = four original foils and all unique pairs at least 32
    # ticks from every generating prototype. This is post hoc, never fitted.
    near = pairs[index[index[:, 1] <= 5, 0]]
    require(len(near)==20, "near coverage")
    good = wave(near)
    upper = float(min(hi, good[:, 520:1021].max(axis=1).min()))
    bad = np.array([(b,a) for a,b in OWN])
    bad_peak = float(wave(bad).max())
    maxima = np.empty(len(pairs))
    for j in range(0, len(pairs), 128):
        sl = slice(j, j+128)
        maxima[sl] = wave(pairs[sl]).max(axis=1)
    far = float(maxima[distance>=32].max())
    lower = float(max(lo, bad_peak, far, good[:, :520].max(), good[:, 1021:].max()))
    return dict(training_gap=float(hi-lo), min_accepted=upper, max_forbidden=lower,
                gap=upper-lower, max_far=far, max_foil=bad_peak,
                in_interval=bool(lower < th <= upper and th!=1),
                min_abs_to_threshold=float(np.abs(maxima-th).min())), maxima-th


def main(root):
    pairs, distance, by_own, _ = panel()
    prediction = json.loads((root/"sweep.json").read_text())
    out = dict(method="after inspection, K1, no threshold changes", groups={})
    for code in "IFDSRAH":
        result, values = {}, []
        for i in range(4):
            name = f"{code}{i+1:02d}"
            r, diff = profile(root, name, pairs, distance, by_own[i])
            result[name] = r
            if prediction["admitted"][name][1]:
                values.append(diff)
        gaps = [r["gap"] for r in result.values()]
        total = dict(models=result, positive_gap=sum(g > 0 for g in gaps), worst=min(gaps),
                     inside=sum(r["in_interval"] for r in result.values()))
        if values:
            best = np.max(values, axis=0)
            counts = [int(np.count_nonzero(best > TOL)), int(np.count_nonzero(best >= 0)),
                      int(np.count_nonzero(best >= -TOL))]
            require(counts[1] == prediction["groups"][code][1]["combined"]["all"]["hit"],
                    f"{code} combined replay")
            total["union_beyond_nominal_within"] = counts
        out["groups"][code] = total
        print(code, total["positive_gap"], total["inside"], total["worst"],
              total.get("union_beyond_nominal_within"))
    with (root/"margin.json").open("x") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
