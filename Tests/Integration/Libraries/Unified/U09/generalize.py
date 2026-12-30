"""Separate recombination from truly unseen directed pairs on a five-site ring."""
from collections import Counter
import ctypes as C
from pathlib import Path
import sys
from design import pair,encode
from levels import train_arch,front,inputs,install,infer
from net import expense,calibrate,observe,vector,train,potential
from report import finish,read_all

dll=C.CDLL(str(Path(__file__).with_name("group.so").resolve()))
I,V=C.c_int,C.POINTER(C.c_int)
dll.clusters.argtypes=[I,I,V,V,I,V,V]
dll.clusters.restype=I
MODES=("bank","dual","pooled")
PARTS=("known","mix","new")
FOLDS=("parallel","cross")


def balance(rows):
    for projection in (0,1,2):
        def signature(x):
            if projection==2:
                return tuple(sorted(k for ts in x.values() for k in ts))
            return tuple(list(x.values())[projection])
        classes=[Counter(signature(x) for x,y in rows.values() if y==sign) for sign in (1,-1)]
        assert classes[0]==classes[1]
    full=[{tuple(tuple(ts) for ts in x.values()) for x,y in rows.values() if y==sign}
          for sign in (1,-1)]
    assert not full[0].intersection(full[1])


def examples(t,fold):
    together=((-12,-12),(12,12))
    different=((-12,12),(12,-12))
    a,b=(together,different) if fold=="parallel" else (different,together)
    groups={}
    for name,distance,variants in (("train",1,a),("known",1,a),("mix",1,b),("new",2,a+b)):
        items={}
        for edge in t["order"]:
            for index,variant in enumerate(variants):
                for jitter in ([False] if name=="train" else [False,True]):
                    for y in (1,-1):
                        key=f"{name}{edge:02}v{index:02}"+("j" if jitter else "t")+("p" if y==1 else "n")
                        x=encode(t,pair(t,edge,y,distance),30 if name=="train" else 80,jitter,variant)
                        items[key]=(x,y)
        balance(items)
        groups[name]=items
    signature=lambda x:tuple(tuple(v-ts[0] for v in ts) for ts in x.values())
    original={signature(x) for x,y in groups["train"].values()}
    assert all(signature(x) not in original for part in ("mix","new") for x,y in groups[part].values())
    return groups["train"],{k:v for p in PARTS for k,v in groups[p].items()}


def label_groups(models,sources):
    ids,counts,flat=[],[],[]
    for m in models:
        x=sources[m["key"]][0]
        addr=m["source"]
        ids.append(addr)
        counts.append(len(x[addr]))
        flat.extend(x[addr])
    labels=(I*len(ids))()
    ok=dll.clusters(24,len(ids),vector(ids),vector(counts),len(flat),vector(flat),labels)
    assert ok==1
    for m,code in zip(models,labels,strict=True):
        m["label"]=int(code)


def pooled(teach):
    history={}
    lower,sources=front(teach,history)
    label_groups(lower,sources)
    raw,upper={},[]
    ensure=True
    if all(m["theta"] for m in lower):
        raw={k:observe(lower,x) for k,(x,y) in teach.items()}
        codes={k:(inputs(lower,raw[k]),y) for k,(x,y) in teach.items()}
        assignments={}
        for k,(x,y) in codes.items():
            support=tuple(a for a,ts in x.items() if ts)
            assignments.setdefault(support,[]).append(k)
        for support,keys in assignments.items():
            labels={codes[k][1] for k in keys}
            if len(labels)!=1 or len(support)!=2:
                ensure=False
                break
            key=keys[0]
            paths=history[key]=train(codes[key][0])
            m=calibrate(paths[-1],[codes[k][0] for k in keys],
                        [x for k,(x,y) in codes.items() if k not in keys])
            upper.append(dict(m,label=codes[key][1],key=key,examples=keys))
    return dict(proposal=dict(lower=lower,upper=upper),history=history,
                hidden_train=raw,feeds=len(raw)*len(lower),
                cost=sum(len(m["peaks"]) for m in lower+upper),
                accepted=ensure and bool(upper) and all(m["theta"] for m in upper),
                **expense(history))


def transfer(t):
    assert len(t["positions"])==5
    output={}
    for fold in FOLDS:
        potential.cache_clear()
        teach,test=examples(t,fold)
        arms={name:train_arch(teach,name) if name!="pooled" else pooled(teach) for name in MODES}
        for d in arms.values():
            install(d)
            assert d["cells"]<=40 and d["contacts"]<=120
        output[fold]=arms
    # Neither fold is used to set a rule or select the results of the other.
    for fold,arms in output.items():
        _,test=examples(t,fold)
        for d in arms.values():
            d["check"]=infer(d["network"],test)
    return output


def report(group):
    totals,flags={},{}
    for r in read_all(group):
        for name in MODES:
            for part in PARTS:
                k=name+"-"+part
                c=totals.setdefault(k,Counter())
                passed=[]
                for fold in FOLDS:
                    d=r[fold][name]
                    subset={s:v for s,v in d["check"].items() if s.startswith(part)}
                    assert len(subset)==(80 if part=="new" else 40)
                    ok=d["accepted"] and all(v["ok"] for v in subset.values())
                    passed.append(ok)
                    c[fold]+=int(ok)
                    c["admit"]+=int(d["accepted"])
                    if d["accepted"]:
                        for key,v in subset.items():
                            for stat in ("ok","miss","false","silent","conflict","outside"):
                                c[stat]+=int(v[stat])
                            c["exact_ok"]+=int(v["ok"] and key[-2]=="t")
                    if part=="known":
                        for stat in ("allocations","probes","edits","cost","feeds","contacts","relays","cells"):
                            c[stat]+=d[stat]
                flags.setdefault(k,[]).append(all(passed))
                c["full"]+=int(all(passed))
    for k,c in totals.items():
        print(k,dict(c))
    finish(group,dict(totals=totals,flags=flags),[("dual-mix","bank-mix"),("dual-new","bank-new")])


if __name__=="__main__":
    report(sys.argv[1])
