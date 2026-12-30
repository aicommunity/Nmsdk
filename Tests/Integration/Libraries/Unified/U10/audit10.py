"""Descriptive audit of saved trials after opening part04. No model selection."""
from collections import Counter
from itertools import pairwise
from pathlib import Path
import json
from coupled import inputs,readcases,read


def success(x,y):
    # A perfect ordered match must pair equal-length lines index by index.
    return y is not None and len(y)==len(x) and all(
        len(a)==len(b) and all(abs(t-u)<=2 for t,u in zip(a,b))
        for a,b in zip(x,y))


def main():
    c,bins=Counter(),Counter()
    delays=[]
    slack=[]
    rates=[]
    costs=[]
    for t in readcases("part04"):
        d=read("part04",t["i"])
        signals=list(inputs(t))
        primary=[]
        for i,((p,x,truth,ends),r) in enumerate(zip(signals,d["rows"],strict=True)):
            assert truth==r["truth"] and p==r["part"] and ends==r["ends"]
            for method,res in r["responses"].items():
                for mode,z in res.items():
                    assert success(r["want"],z["got"])==z["score"]["ok"]
            if p=="pair24":
                starts=r["starts"]["actual"]
                assert all(k<=780 for s in starts for k in s)
                c["unrepresentable"]+=int(any(b-a<=20 for s in starts for a,b in pairwise(s)))
            if p!="standard":
                continue
            # The two opposite labels of the same edge have identical
            # start and end. Their intermediate event is the first cue.
            other=signals[i+6 if truth[0]==1 else i-6]
            assert other[2]==[-truth[0]] and other[0]==p and other[3]==ends
            first=min(
                tick for a in x for tick in set(x[a])^set(other[1][a]))
            assert all(x[a][0]==other[1][a][0] and x[a][-1]==other[1][a][-1] for a in x)
            slack.append(min(s[0] for s in r["want"])-first)
            starts=r["starts"]
            assert starts["timed"]==starts["actual"]
            tick,=sum(starts["actual"],[])
            shift=tick-ends[0]-22
            delays.append(tick-ends[0])
            modes=r["responses"]["parallel"]
            actual=modes["actual"]
            assert modes["timed"]["got"]==actual["got"]
            assert [[k+shift for k in line] for line in modes["ideal"]["got"]]==actual["got"]
            ok=actual["score"]["ok"]
            ref=r["responses"]["record"]["actual"]["score"]["ok"]
            assert ref==int(abs(shift)<=2)
            c["ok_with_reference_"+str(ref)]+=ok
            c["n_reference_"+str(ref)]+=1
            c["correct_exact_input" if i%2==0 else "correct_noisy_input"]+=ok
            c["n_plus" if truth[0]==1 else "n_minus"]+=1
            c["correct_plus" if truth[0]==1 else "correct_minus"]+=ok
            bins[shift,ok]+=1
            primary.append(ok)
        assert len(primary)==16
        rates.append(sum(primary)/16)
    print("standard",dict(c),"shift and success",sorted(bins.items()))
    print("latency",min(delays),max(delays),"first response minus first cue",min(slack),max(slack))
    import numpy as np
    interval=lambda v:np.quantile(np.random.default_rng(20261230).choice(v,(10000,len(v))).mean(axis=1),[.025,.975])
    print("mean and percentile interval, families",np.mean(rates),interval(rates))
    for f in ("part01","part02","part03","part04"):
        costs.append(json.loads(Path("work","native-"+f,"counts.json").read_text()))
    print("native",max(r["worst"] for r in costs),
          {k:sum(r[k] for r in costs) for k in ("arrivals","jobs","records","spikes")})


if __name__=="__main__":
    main()
