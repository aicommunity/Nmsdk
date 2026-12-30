"""Count paired task outcomes and costs after freezing all decisions."""
from pathlib import Path
import sys
import json
from collections import Counter
import numpy as np
from scipy.stats import binomtest
from trial import load
from samples import GROUPS, TAGS


def paired(a, b, pairs):
    x = np.asarray([int(r[a]["solved"])-int(r[b]["solved"]) for r in pairs])
    w, l = int(sum(x > 0)), int(sum(x < 0))
    p = binomtest(w, w+l).pvalue if w+l else 1.
    diff = np.random.default_rng(20261230).choice(x, (10000, len(x))).mean(axis=1)
    return dict(a=a, b=b, win=w, loss=l, delta=float(x.mean()), p=float(p),
                interval=np.quantile(diff, [.025, .975]).tolist())


def summary(items, m):
    count, err, pre = Counter(), Counter(), Counter()
    costs, peak, minimum = [], [], []
    for case in items:
        r = case["records"][m]
        for field in ("admitted", "solved", "retained", "fixed_old", "fixed_all", "delicate", "scaled"):
            count[field] += int(r.get(field, False))
        count["unstable"] += len(r["final"]["sensitive"])
        count["refused"] += not r["admitted"]
        count["stable_old_before"] += all(k not in case["before"]["errors"] for k in ["old", "omit01"])
        count["accepted_lost"] += int(r["admitted"] and not r["retained"])
        count["final_correct"] += int(not r["final"]["errors"])
        count["late"] += sum(k in r["final"]["errors"] and case["labels"][k] for k in case["labels"])
        count["false"] += sum(k in r["final"]["errors"] and not case["labels"][k] for k in case["labels"])
        err.update(r["final"]["errors"])
        pre.update(r["previous"]["errors"])
        trace = r["probes"]
        if trace:
            assert len(trace) <= 20 and trace[-1][1]-trace[-1][2] == sorted((p[1] for p in case["original"][0]), reverse=True)[1]
            assert all(0 < abs(x[0]-y[0]) <= 64 for x, y in zip(trace, trace[1:]))
        costs.append([len(trace), r["presentations"], *r["size"]])
        if "gap" in r:
            peak.append(r["gap"])
        minimum.append(r["cal"]["hi"]-r["cal"]["lo"])
    return dict(counts=dict(count), errors=dict(err), previous=dict(pre), size=np.mean(costs, axis=0).tolist(),
                totals=np.sum(costs, axis=0).tolist(), gap=[min(peak), max(peak)] if peak else [],
                interval=[min(minimum), max(minimum)])


def report(group):
    cases = {tag: [load(group, i, tag) for i in range(1, GROUPS[group]+1)] for tag in TAGS}
    part = int(group[-2:])
    out = {}
    for task in ("normal", "veto"):
        stats = out[task] = {}
        for tag in (*TAGS, "all"):
            items = [x[task] for k, rows in cases.items() if tag in (k, "all") for x in rows]
            stats[tag] = {m: summary(items, m) for m in items[0]["records"]}
            print(task, tag, {m: v["counts"]["solved"] for m, v in stats[tag].items()})
            if tag == "all":
                for m, v in stats[tag].items():
                    c = v["counts"]
                    print(m, *(c[f] for f in ("admitted","retained","fixed_old","fixed_all","scaled",
                                              "unstable","delicate","late","false")), v["errors"],
                          np.round(v["size"], 3), v["gap"])
    main = [x["normal"]["records"] for x in cases["six"]]
    contrasts = {1:[("D","N")], 2:[("S","D"),("B","D")], 3:[("X","copy"),("X","S")]}
    out["pairs"] = [paired(a, b, main) for a,b in contrasts[part]]
    if part == 3:
        pairs = []
        for g in ("part01", "part02"):
            pairs.extend(json.loads(Path("work/"+g+".json").read_text())["pairs"])
        pairs.extend(out["pairs"])
        assert len(pairs) == 5
        highest = 0.
        for i, p in enumerate(sorted(pairs, key=lambda x:x["p"])):
            highest = max(highest, min(1., p["p"]*(5-i)))
            p["holm"] = highest
        out["all_pairs"] = pairs
    print(out.get("all_pairs", out["pairs"]))
    with open("work/"+group+".json", "x") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    report(sys.argv[1])
