"""Audit only. No alternative threshold enters the experiment."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from cases import inputs
from report import read
from score import MODES, TOL, POS, first, predict, cuts, last
from validate import design, row


def audit(group, action):
    root = Path("work")/("edges-"+group)
    if action == "prepare":
        root.mkdir()
    stats, selected = {}, set()
    examples = list(map(json.loads, Path(f"protocol/data/{group}.jsonl").read_text().splitlines()))
    for i, family in enumerate(read(group)):
        for tag, task in family.items():
            learn, test = inputs(examples[i][tag])
            for m in MODES:
                r = task["modes"][m]
                paths = r["steps"][-1]
                jobs = [(k, r[k], paths) for k in ("K0", "K1", "K2")]
                jobs += [(k, r[k]["K1"], p) for k, p in cuts(m, paths) if k in r]
                for k, data, geometry in jobs:
                    if not (data["sensitive"] or data["uncertain"]):
                        continue
                    key = m+"-"+k
                    c = stats.setdefault(key, Counter())
                    c["affected"] += 1
                    c["sensitive"] += len(data["sensitive"])
                    c["boundary"] += data["uncertain"]
                    c["solved"] += data["ok"]
                    c["refused"] += not data["admitted"]
                    lo, hi, th = data["bounds"]
                    control = {"center": learn["center"], **test}
                    waves = {n: predict(geometry, x) for n, x in control.items()}
                    possible = hi+TOL > lo-TOL
                    for n, v in waves.items():
                        if n in ("empty", "extra"):
                            continue
                        if n in POS or n == "center":
                            t = last(control[n])
                            possible &= first(v[:t], th+TOL) < 0 and first(v[t:t+501], th-TOL) >= 0
                        else:
                            possible &= first(v, th+TOL) < 0
                    c["possible"] += int(possible)
                    # Check every T05 A-K0 tie, otherwise the first case per stratum.
                    label = (tag, key, data["admitted"], i if (tag, key) == ("T05", "A-K0") else 0)
                    if label in selected or m == "C":
                        continue
                    selected.add(label)
                    prefix = f"{i+1:03}-{tag}-{key}-"+("yes" if data["admitted"] else "no")
                    sample = list(dict.fromkeys(["center", *data["sensitive"]]))
                    lines = learn["center"]
                    spec = [design(m, lines, geometry), " ".join(map(str, [len(lines), *lines]))]
                    # If not admitted these are passive records, not classification.
                    threshold = th if data["admitted"] else 1.
                    spec.extend(row(n, threshold, control[n]) for n in sample)
                    path = root/(prefix+".txt")
                    text = "\n".join(spec)+"\n"
                    if action == "prepare":
                        with path.open("x") as f:
                            f.write(text)
                        continue
                    assert path.read_text() == text
                    folder = root/prefix
                    assert (folder/"final.txt").read_text().strip() == spec[0]
                    vals = np.loadtxt(folder/"trace.tsv", skiprows=1, dtype=str).reshape(-1, 1600, 4)
                    for n, result in zip(sample, vals, strict=True):
                        assert np.all(result[:, 0] == n)
                        v = waves[n]
                        crossing = first(v, threshold)
                        actual = first(result[:, 3].astype(float), .5)
                        end = 1600 if actual < 0 else actual+1
                        assert np.max(np.abs(v[:end]-result[:end, 2].astype(float))) < TOL
                        if crossing != actual:
                            low = first(v, threshold-TOL)
                            high = first(v, threshold+TOL)
                            assert low >= 0 and (high < 0 or actual >= 0 and actual <= high)
                            assert actual < 0 or low <= actual
                            c["different"] += 1
                            print("roundoff", prefix, n, crossing, actual)
                        c["checked"] += 1
    print(json.dumps(stats, sort_keys=True))


if __name__ == "__main__":
    audit(*sys.argv[1:])
