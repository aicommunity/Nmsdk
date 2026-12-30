"""Descriptive audit after opening part03. Never feed identities to either layer."""
from collections import Counter
import numpy as np
from design import routes
from run import read
from generalize import PARTS,FOLDS,MODES,examples
from levels import dictionary


def expected(m,sources,x):
    addr=m["source"]
    v=sources[m["key"]][0][addr]
    w=x[addr]
    return abs((w[1]-w[0])-(v[1]-v[0]))<=6


def support(models,ticks):
    return frozenset(m["label"] for m,i in zip(models,ticks,strict=True) if i>=0)


def inspect():
    counts=Counter()
    times={(m,p):[] for m in MODES for p in PARTS}
    lucky=set()
    for t in routes("part03"):
        r=read("part03",t["i"])
        for f in FOLDS:
            a,b=examples(t,f)
            sources=dictionary(a)
            for mode in MODES:
                d=r[f][mode]
                assert d["accepted"]
                models=d["network"]["lower"]
                patterns={support(models,ticks):a[k][1] for k,ticks in d["hidden_train"].items()}
                for k,(x,y) in b.items():
                    v=d["check"][k]
                    part=next(p for p in PARTS if k.startswith(p))
                    if v["ok"]:
                        times[mode,part].append(v["first"]-80)
                        if mode=="bank" and part=="mix":
                            lucky.add(t["i"])
                    if models:
                        ticks=v["hidden"]
                        assert all(expected(m,sources,x)==(tick>=0)
                                   for m,tick in zip(models,ticks,strict=True))
                        ids=support(models,ticks)
                        assert len(ids)==2
                        counts[mode,part,patterns.get(ids)==y,ids in patterns]+=1
    print(counts)
    print("bank, any mix",len(lucky))
    print("median from nominal start",[(k,len(v),np.median(v)) for k,v in times.items() if v])


if __name__=="__main__":
    inspect()
