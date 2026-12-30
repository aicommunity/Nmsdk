"""Descriptive summaries. Pair by family, never by correlated presentations."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import binomtest
from cases import SIZES, SHAPES
from score import MODES, POS, cuts


def read(group):
    result = []
    for i in range(1, SIZES[group]+1):
        with gzip.open(f"work/{group}/{i:03}.json.gz") as f:
            record = json.load(f)
        assert record["index"] == i and record["tasks"].keys() == SHAPES.keys()
        result.append(record["tasks"])
    return result


def describe(tasks, key, mode):
    counts, totals, timing, sizes, admitted_sizes = Counter(), Counter(), [], [], []
    reasons = Counter()
    for x in tasks:
        item = x["modes"][mode]
        r, c = item[key], item["cost"]
        reasons.update(item["reasons"])
        counts["tasks"] += 1
        counts["admitted"] += r["admitted"]
        counts["ok"] += r["ok"]
        counts["full"] += r["full"]
        counts["unstable"] += len(r["sensitive"])
        counts["boundary"] += r["uncertain"]
        sizes.append([c["probes"]+x["prices"][int(key[1])], c["probes"], c["tried"],
                      *c["size"], *c["maximum"], *c["add"], *c["remove"]])
        if not r["admitted"]:
            continue
        admitted_sizes.append(sizes[-1])
        for name in POS:
            totals[name] += 1
            counts[name] += name in r["missed"]
            if name not in r["missed"]:
                timing.append(r["ticks"][name]-x["target"][name])
        for name in x["negatives"]:
            k = "far" if name.startswith("far") else name
            totals[k] += 1
            counts[k] += name in r["errors"]
        if "extra" in r["errors"]:
            counts["before"] += r["ticks"]["extra"] < x["target"]["origin"]-37+40
    hits = sum(totals[k]-counts[k] for k in POS)
    neg = sum(totals[k] for k in ("far", "drop", "swap"))
    misses = sum(counts[k] for k in POS)
    fp = sum(counts[k] for k in ("far", "drop", "swap"))
    bal = .5*(hits/(hits+misses)+1-fp/neg) if neg and hits+misses else None
    return dict(n=dict(counts), exposures=dict(totals), misses=misses, false=fp, negatives=neg,
                balanced=bal, latency=float(np.mean(timing)) if timing else None,
                costs=np.mean(sizes, axis=0).tolist(), totals=np.sum(sizes, axis=0).tolist(),
                admitted_costs=np.mean(admitted_sizes, axis=0).tolist() if admitted_sizes else None,
                reasons=dict(reasons))


def comparison(x, y, a, b):
    d = np.asarray(x, dtype=int)-np.asarray(y, dtype=int)
    wins, losses = int(sum(d > 0)), int(sum(d < 0))
    p = binomtest(wins, wins+losses, p=.5).pvalue if wins+losses else 1.
    sampled = np.random.default_rng(20261230).choice(d, (10000, len(d))).mean(axis=1)
    return dict(pair=[a, b], success=[sum(x), sum(y)], wins=wins, losses=losses,
                difference=float(d.mean()), interval=np.quantile(sampled, [.025, .975]).tolist(),
                upper_disagreement=1-.05**(1/len(d)) if not wins+losses else None, p=p)


def report(group):
    rows = read(group)
    summary = {}
    for tag in [*SHAPES, "all"]:
        tasks = [x for family in rows for k, x in family.items() if tag in (k, "all")]
        summary[tag] = {m: {key: describe(tasks, key, m) for key in ("K0", "K1", "K2")} for m in MODES}
    primary = [r["P03"]["modes"] for r in rows]
    pairs = []
    if group == "transfer":
        for a, b in ("AS", "HA"):
            pairs.append(comparison([x[a]["K1"]["ok"] for x in primary],
                                    [x[b]["K1"]["ok"] for x in primary], a, b))
    else:
        for m in MODES:
            for name, _ in cuts(m, []):
                if m != "R":
                    pairs.append(comparison([x[m]["K1"]["ok"] for x in primary],
                                            [x[m][name]["K1"]["ok"] for x in primary], m, name))
    summary["complete"] = {m: sum(all(f[tag]["modes"][m]["K1"]["ok"]
                                     for tag in SHAPES if tag.startswith("P")) for f in rows)
                           for m in MODES}
    summary["pairs"] = pairs
    with open(f"work/{group}.json", "x") as f:
        json.dump(summary, f, allow_nan=False, indent=1)
    print("solved with K1", *MODES)
    for tag in [*SHAPES, "all"]:
        print(tag, *(summary[tag][m]["K1"]["n"]["ok"] for m in MODES))
    print("six", summary["complete"])
    print("P03 K0 K1 K2 extended refused misses/actual-positive false/actual-negative"
          " far swap drop extra early duration sizes")
    for m in MODES:
        s = summary["P03"][m]
        k = s["K1"]
        c = Counter(k["n"])
        print(m, *(v["n"]["ok"] for v in s.values()), c["full"], c["tasks"]-c["admitted"],
              f'{k["misses"]}/{3*c["admitted"]}', f'{k["false"]}/{k["negatives"]}',
              *(c[t] for t in ("far", "swap", "drop", "extra", "before")),
              *np.round(k["costs"][:6], 2))
    print("sensitive ticks / boundaries",
          [(m, k, v["n"]["unstable"], v["n"]["boundary"]) for m in MODES
           for k, v in summary["all"][m].items() if v["n"]["unstable"] or v["n"]["boundary"]])
    for p in pairs:
        print(p)


if __name__ == "__main__":
    report(sys.argv[1])
