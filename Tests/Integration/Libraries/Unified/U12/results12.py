"""Prespecified family-level comparisons and supplementary event accounting."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys
import numpy as np
from scipy.stats import binom, binomtest
from design12 import readcases
from study10 import read

PAIRS = [
    ("standard-parallel-actual","standard-parallel-ideal"),
    ("standard-parallel-actual","standard-record-actual"),
    ("2-inside-actual","2-inside-ideal"),
    ("2-inside-ideal","2-inside-ideal-copy"),
    ("1-inside-ideal","1-inside-ideal-nearest"),
    ("2-repeat-actual","2-repeat-wait"),
]


def interval(values):
    rng = np.random.default_rng(20261230)
    a = rng.choice(values, (10000, len(values))).mean(axis=1)
    return np.quantile(a, [.025,.975]).tolist()


def family(g,t):
    c,v,a = (read(g+k,t["i"]) for k in "cva")
    stats = defaultdict(Counter)
    cost = Counter()
    steps = c["steps"]
    accepted = all(step["accepted"] for step in steps)
    cost.update(bank_steps=sum(s["accepted"] for s in steps),
                probes=sum(s["probes"] for s in steps), calibrations=sum(s["cost"] for s in steps))
    for k in ("cells","contacts","relays"):
        cost[k] += steps[-1][k]
    margins = [min(m["theta"]-m["lo"],m["hi"]-m["theta"])
               for m in steps[-1]["network"]["upper"]]
    for name in ("parallel","record"):
        model = c["generators"][name]
        for k in ("accepted","cells","paths","probes","stored","relays"):
            cost[name+"-"+k] += model[k]
    for key,model in v["models"].items():
        cost[key+"-accepted"] += model["accepted"]
        for k,n in model["cost"].items():
            cost[key+"-"+k] += n

    def add(key, s, admitted):
        line = stats[key]
        line.update(s)
        line["n"] += 1
        line["admitted"] += int(admitted)
        line["passed"] += int(admitted and s["ok"])

    for r in c["rows"]:
        p = r["part"]
        if (p.startswith("pair") and g=="part02") or (not p.startswith("pair") and g=="part03"):
            continue
        rec = r["recognition"]
        detail = dict(rec, ok=rec["class_ok"])
        events = sorted((u,1-2*k) for k,line in enumerate(r["starts"]["actual"]) for u in line)
        for y in (1,-1):
            for sign,end in zip(r["truth"],r["ends"],strict=True):
                if y==sign:
                    hits=[(u,z) for u,z in events if end<=u<=end+80]
                    name = "pos" if y==1 else "neg"
                    detail[name] = detail.get(name,0)+1
                    detail[name+"_ok"] = detail.get(name+"_ok",0)+int(len(hits)==1 and hits[0][1]==y)
                    if len(hits)==1 and hits[0][1]==y:
                        detail["latency"] = detail.get("latency",0)+hits[0][0]-end
        # Additional pulses beyond one correctly signed event per window.
        correct_windows = sum(any(z==sign and end<=u<=end+80 for u,z in events)
                              for sign,end in zip(r["truth"],r["ends"],strict=True))
        detail["spurious"] = rec["pulses"]-correct_windows
        add(p+"-class",detail,accepted)
        for method,modes in r["responses"].items():
            for mode,d in modes.items():
                add(p+"-"+method+"-"+mode,d["score"],accepted and c["generators"][method]["accepted"])

    for r in v["rows"]:
        p = r["part"]
        if (len(r["ends"])==2 and g=="part02") or (len(r["ends"])!=2 and g=="part03"):
            continue
        for key,ans in r["answers"].items():
            for mode,d in ans["modes"].items():
                s = dict(d["score"])
                s["silent"] = int(d["got"]==[[],[]])
                add(key+"-"+p+"-"+mode,s,accepted and v["models"][key]["accepted"])
    for line in stats.values():
        line["full"] = int(line["passed"]==line["n"])
    if g!="part03":
        for key,s in a["baseline"].items():
            stats[key].update(dict(s,admitted=int(accepted)*s["n"],passed=int(accepted)*s["ok"],
                                   full=int(accepted)*s["full"]))
    return stats, cost, margins, a["signals"] if g!="part02" else {}


def summarize(g):
    groups = ("dev","tune") if g=="pilot" else (g,)
    total, flags, signals, rates = (defaultdict(tp) for tp in (Counter,list,Counter,list))
    cost = Counter()
    margins = []
    for group in groups:
        for t in readcases(group):
            d,z,window,pairs = family(group,t)
            cost.update(z)
            margins.extend(window)
            reg = d.get("standard-class")
            if reg and reg["right"]:
                rates["class-latency"].append(reg["latency"]/reg["right"])
            for k,line in d.items():
                total[k].update(line)
                flags[k].append(line["full"])
                rates[k].append(line["passed"]/line["n"])
            for p,s in pairs.items():
                signals[p].update(s)
    n = len(next(iter(flags.values())))
    assert all(len(v)==n for v in flags.values())
    comparisons=[]
    for left,right in PAIRS:
        if left not in flags:
            continue
        x = np.subtract(flags[left],flags[right])
        win,loss = int(sum(x>0)),int(sum(x<0))
        p = float(binomtest(win,win+loss).pvalue) if win+loss else 1.
        comparisons.append(dict(left=left,right=right,wins=win,losses=loss,p=p,
                                diff=float(x.mean()),ci=interval(x)))
    assert len(comparisons)=={"pilot":6,"part02":5,"part03":1}[g]
    focus=("class-latency","standard-class","standard-parallel-actual","standard-record-actual",
           "1-inside-actual","2-inside-actual","2-outside-actual","2-repeat-actual",
           "2-late-wait","2-pair-actual","2-crowded-actual","pair56-parallel-actual")
    ci = {k:[float(np.mean(rates[k])),*interval(rates[k])] for k in focus if k in rates}
    summary = dict(n=n, total=total, flags=flags, cost=cost, signals=signals, ci=ci,
                   margin=[min(margins),float(np.median(margins)),max(margins)], comparisons=comparisons)
    with Path("work",g+".json").open("x") as f:
        json.dump(summary,f,sort_keys=True,allow_nan=False)
    print(g,n,"admissions",cost["bank_steps"],"margin",summary["margin"])
    print("comparisons",[(p["left"],p["wins"],p["losses"]) for p in comparisons])
    for key in ("standard-class","standard-parallel-actual","standard-record-actual",
                "1-inside-actual","2-inside-actual","2-repeat-actual","2-repeat-wait","2-late-wait"):
        if key in total:
            print(key,*(total[key][k] for k in ("n","passed","full","relative_n","relative_ok")))
    if g=="pilot":
        n = len(readcases("part02"))
        critical = int(binom.isf(.05/12,n,.5))+1
        print("all discordant", n, critical, binom.sf(critical-1,n,.625))


def final():
    pairs = []
    for g in ("part02","part03"):
        pairs += json.loads(Path("work",g+".json").read_text())["comparisons"]
    assert [(p["left"],p["right"]) for p in pairs]==PAIRS
    high = 0.
    for i,r in enumerate(sorted(pairs,key=lambda q:q["p"])):
        high=max(high,min(1.,(len(pairs)-i)*r["p"]))
        r["holm"]=high
    for p in pairs:
        print(p)
    with Path("work","pairs.json").open("x") as f:
        json.dump(pairs,f,indent=2,allow_nan=False)


if __name__=="__main__":
    if sys.argv[1]=="final":
        final()
    else:
        summarize(sys.argv[1])
