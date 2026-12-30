"""Report both individual responses and joint solutions in each route."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import binomtest
from motion import routes
from series import MODES, read


def good(r,prefix=""):
    if r["admit"]:
        assert any(k.startswith(prefix) for k in r["check"]["ticks"])
    return r["admit"] and not any(k.startswith(prefix) for k in r["check"]["errors"])


def paired(first,second):
    diff = np.array(first,dtype=int)-np.array(second,dtype=int)
    wins = int(sum(diff>0))
    losses = int(sum(diff<0))
    p = float(binomtest(wins,wins+losses).pvalue) if wins+losses else 1.
    samples = np.random.default_rng(20261230).choice(diff,(10000,len(diff))).mean(axis=1)
    return dict(wins=wins,losses=losses,p=p,diff=float(diff.mean()),
                interval=np.quantile(samples,[.025,.975]).tolist())


def summary(group,prefixes,contrasts):
    totals,flags = {},{}
    for t in routes(group):
        data = read(group,t["i"])
        for code in data["direct"]:
            for mode in MODES:
                name = code+"-"+mode
                c = totals.setdefault(name,Counter())
                flags.setdefault(name,[])
                pair = [d[code][mode] for d in data.values()]
                flags[name].append(all(r["ok"] for r in pair))
                c.update(dict(admit_pair=int(all(r["admit"] for r in pair)),solved_pair=int(flags[name][-1])))
                for x in prefixes:
                    c[x]+=int(all(good(r,x) for r in pair))
                for d in data.values():
                    exp = d[code]
                    r = exp[mode]
                    c.update(dict(admit=int(r["admit"]),solved=int(r["ok"]),
                                  misses=r.get("misses",0),false=r.get("false",0),
                                  unstable=sum(len(r.get(q,{}).get("sensitive",[])) for q in ("fit","check")),
                                  contacts=r["size"][2],relays=r["size"][3],
                                  probes=exp["probes"] if mode=="grown" else 0,
                                  changes=exp["changes"] if mode=="grown" else 0,
                                  calibration=exp["calibration"]))
    print("method",*next(iter(totals.values())))
    for name,c in totals.items():
        print(name,*c.values())
    pairs = [dict(names=[a,b],**paired(flags[a],flags[b])) for a,b in contrasts]
    if group=="part04":
        prior = [json.loads(Path("work",g+".json").read_text()) for g in ("part02","part03")]
        pairs = prior[0]["pairs"]+prior[1]["pairs"]+pairs
        assert len(pairs)==6
        high = 0.
        for j,r in enumerate(sorted(pairs,key=lambda p:p["p"])):
            high=max(high,min(1.,r["p"]*(len(pairs)-j)))
            r["holm"]=high
    print(pairs)
    with Path("work",("dev02" if group=="dev" else group)+".json").open("x") as f:
        json.dump(dict(totals=totals,pairs=pairs,flags=flags),f,indent=1)


if __name__=="__main__":
    summary(sys.argv[1],["normal","fast","slow"],[("raw-grown","raw-unit"),
            ("fold-grown","raw-grown"),("address-grown","raw-grown")])
