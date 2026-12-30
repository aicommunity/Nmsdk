"""Audit only saved states. No fitted choices or tuned tolerances."""
from collections import Counter
import json
from pathlib import Path
import numpy as np
from cases11 import readcases,MID,OUT
from study10 import read
from combined import PAIRS


def correct(want,got):
    return got is not None and all(len(a)==len(b) and all(abs(x-y)<=2 for x,y in zip(a,b))
                                   for a,b in zip(want,got,strict=True))


def audit(g="part04"):
    totals=json.loads(Path("work",g+".json").read_text())
    c=Counter()
    codes={p:Counter() for p in PAIRS}
    delay=Counter()
    rates=[]
    for t in readcases(g):
        rows=read(g,t["i"])["rows"]
        normal=[r for r in rows if r["part"] in ("inside","outside")]
        assert len(normal)==80
        for i in range(0,len(normal),5):
            same=normal[i:i+5]
            assert [r["ds"][0] for r in same]==list(MID+OUT)
            assert all(r["observed"]==same[0]["observed"] and
                       r["starts"]["actual"]==same[0]["starts"]["actual"] for r in same)
            c["fixed_inputs"]+=1
        passed=0
        for r in rows:
            p=r["part"]
            for key,answer in r["answers"].items():
                for mode,record in answer["modes"].items():
                    assert correct(answer["target"],record["got"])==record["score"]["ok"]
            if p in PAIRS:
                codes[p][len(r["signals"])]+=1
                codes[p]["matching_slots"]+=int([i+40 for tick,i in r["signals"]]==r["ds"])
            if p not in ("inside","outside"):
                continue
            assert r["starts"]["actual"]==r["starts"]["timed"]
            ((u,channel),)=r["starts"]["actual"]
            ((v,label),)=r["starts"]["ideal"]
            assert channel==label
            delta=u-v
            if p=="inside":
                delay[delta]+=1
                passed+=r["answers"]["2"]["modes"]["actual"]["score"]["ok"]
                c["class"+str(label+1).zfill(2)]+=1
            for key,ans in r["answers"].items():
                modes=ans["modes"]
                y=modes["actual"]["got"]
                assert modes["timed"]["got"]==modes["memory"]["got"]==y
                assert y==[[k+delta for k in ts] for ts in ans["target"]]
                assert modes["swapped"]["score"]["donor"] and not modes["swapped"]["score"]["relative_ok"]
                assert modes["reset"]["got"]==[[],[]]
        rates.append(passed/48)
    rng=np.random.default_rng(20261230)
    ci=np.quantile(rng.choice(rates,(10000,len(rates))).mean(axis=1),[.025,.975])
    print("counts",c,"delay",delay,"mean and interval",np.mean(rates),ci)
    print("marker messages",codes)
    for k in ("1-inside-actual","2-inside-actual","2-late-wait","2-pair-wait","2-repeat-wait"):
        print(k,totals["totals"][k])
    for key in ("1","2"):
        for p in ("inside","outside","stretch","pair","reverse","repeat","late","crowded","quiet"):
            print(key,p,[(mode,*(v[k] for k in ("n","full","ok","exact","invalid")),
                          v.get("relative_ok"),v.get("effective_ok")) for mode in
                ("ideal","timed","actual","memory","swapped","first","wait")
                if (v:=totals["totals"].get(key+"-"+p+"-"+mode))])


if __name__=="__main__":
    audit()
