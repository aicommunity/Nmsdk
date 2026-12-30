"""Paired comparisons on one predeclared task per family."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import binomtest
from families import SIZES, SHAPES
from study import read


def aggregate(rows):
    out = {}
    for method in rows[0]["records"]:
        count, errors = Counter(), Counter()
        for item in rows:
            r = item["records"][method]
            for k in ("ok","retained","train_ok","exact","aligned","submitted",
                      "probes","misses","false","eligible","matched","attempts","contacts"):
                count[k] += int(r.get(k, 0))
            count["tasks"] += 1
            count["solved_elsewhere"] += int(r["ok"] and not r["exact"])
            count["unstable"] += len(r["train"]["sensitive"])+len(r["test"]["sensitive"])
            count["units"] += r["size"][-1]
            count["old_units"] += sum(p[-1] for p in item["parent"][0])
            errors.update(r["test"]["errors"])
        out[method] = dict(count=count, errors=errors)
    return out


def compare(rows,a,b,metric):
    diffs = np.array([int(r["records"][a][metric])-int(r["records"][b][metric]) for r in rows])
    p, q = int(sum(diffs>0)), int(sum(diffs<0))
    prob = float(binomtest(p,p+q).pvalue) if p+q else 1.
    samples = np.random.default_rng(20261230).choice(diffs,(10000,len(diffs))).mean(axis=1)
    return dict(pair=[a,b,metric],win=p,loss=q,difference=float(diffs.mean()),
                interval=np.quantile(samples,[.025,.975]).tolist(),p=prob)


def main(group):
    parts = {tag:[read(group,i,tag) for i in range(1,SIZES[group]+1)] for tag in SHAPES}
    out = {}
    for source in ("blank","busy"):
        strata = out[source] = {}
        for tag in (*SHAPES,"all"):
            rows = [r[source] for k, entries in parts.items() if k==tag or tag=="all" for r in entries]
            stats = strata[tag] = aggregate(rows)
            print(source,tag," ".join(k+"="+str(v["count"]["ok"])+"/"+str(v["count"]["exact"])
                                       for k,v in stats.items()))
            if tag=="all":
                print("method retained train_ok aligned submitted probes misses false unstable units_added")
                for name,r in stats.items():
                    c = r["count"]
                    print(name,*(c[k] for k in ("retained","train_ok","aligned","submitted","probes",
                                               "misses","false","unstable")),c["units"]-c["old_units"])
    primary = [r["busy"] for r in parts["repeat06"]]
    contrasts = {"part01": [("marked","memory","exact"),("known","wrong","ok")],
                 "part02": [("difference","reward","ok"),("difference","direction","ok")],
                 "part03": [("marked","free","ok"),("clock","marked","ok")]}
    out["pairs"] = [compare(primary,*x) for x in contrasts[group]]
    if group=="part03":
        pairs = []
        for prior in ("part01","part02"):
            pairs.extend(json.loads(Path("work/"+prior+".json").read_text())["pairs"])
        pairs += out["pairs"]
        assert len(pairs)==6
        bound = 0.
        for i,pair in enumerate(sorted(pairs,key=lambda p:p["p"])):
            bound=max(bound,min(1.,pair["p"]*(6-i)))
            pair["holm"]=bound
        out["combined"]=pairs
    print(out.get("combined",out["pairs"]))
    with open("work/"+group+".json","x") as f:
        json.dump(out,f,indent=1)


if __name__=="__main__":
    main(sys.argv[1])
