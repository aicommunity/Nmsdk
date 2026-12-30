"""Two serial tiers of PulseLib designs. Only emitted spikes link the tiers."""
from collections import Counter
import sys
import numpy as np
from design import episodes
from net import specs,fit_one,expense,resources,observe,classify,last,calibrate
from report import read_all,finish


def dictionary(teach):
    # Allocate by first occurrence of an input train, not by physical position.
    vocab={}
    for x,_ in teach.values():
        for addr,ts in x.items():
            code=(addr,tuple(k-ts[0] for k in ts))
            if code not in vocab:
                vocab[code]=({addr:ts},len(vocab)+1)
    return {f"feature{i:02}":v for i,v in enumerate(vocab.values())}


def inputs(models,ticks):
    # An output address conducts a 20-tick pulse at the first response.
    lines={m["label"]:[] for m in models}
    for m,t in zip(models,ticks,strict=True):
        if t>=0:
            addr=m["label"]
            if not lines[addr] or lines[addr][0]>t:
                lines[addr]=[t]
    return dict(sorted(lines.items()))


def front(teach,history):
    sources=dictionary(teach)
    history.update(specs({k:v for k,v in sources.items() if k not in history}))
    models=[]
    for key,(x,unit) in sources.items():
        others=[z for z,_ in sources.values() if z.keys()==x.keys() and z!=x]
        m=calibrate(history[key][-1],[x],others)
        models.append(dict(m,label=unit,key=key,source=next(iter(x))))
    return models,sources


def train_arch(teach,mode,history=None,group=None):
    if history is None:
        history={}
    prior=set(history)
    codes=teach
    lower=[]
    raw={}
    feeds=0
    if mode!="bank":
        lower,sources=front(teach,history)
        if group is not None:
            group(lower,sources)
        if all(m["theta"] for m in lower):
            raw={k:observe(lower,x) for k,(x,y) in teach.items()}
            codes={k:(inputs(lower,raw[k]),y) for k,(x,y) in teach.items()}
            feeds=len(teach)*len(lower)
        else:
            codes={}
    upper=[]
    usable=bool(codes) and all(0<sum(map(len,x.values()))<=6 for x,_ in codes.values())
    if usable:
        # Re-grow stage two on changed first-layer timing. A direct detector
        # and a local dictionary entry retain their original growth history.
        touched={k:v for k,v in codes.items() if mode!="bank" or k not in history}
        history.update(specs(touched))
        upper=[fit_one(history[k][-1],k,codes) for k in codes]
    new={k:h for k,h in history.items() if k not in prior or (mode!="bank" and k in codes)}
    cal=sum(len(m["peaks"]) for m in lower+upper)
    network=dict(lower=lower,upper=upper)
    return dict(proposal=network,history=new,hidden_train=raw,feeds=feeds,cost=cal,
                accepted=bool(upper) and all(m["theta"] for m in upper),
                **expense(new))


def infer(net,records,mask=None):
    lower,upper=net["lower"],net["upper"]
    results={}
    for k,(x,y) in records.items():
        if mask is not None:
            x={a:(times if a==mask else []) for a,times in x.items()}
        ticks=observe(lower,x)
        z=inputs(lower,ticks) if lower else x
        r=classify(upper,observe(upper,z),y,last(x))
        results[k]=dict(r,hidden=ticks)
    return results


def install(d,previous=None):
    if previous is None:
        previous=dict(lower=[],upper=[])
    net=d["proposal"] if d["accepted"] else previous
    d.update(network=net,**resources(net["lower"]+net["upper"]))
    return net


def progressive(t):
    groups=episodes(t)
    log=[]
    methods=("bank","dual")
    learned,states={},{}
    histories={m:{} for m in methods}
    for teach,_ in groups:
        learned.update(teach)
        stage={}
        for name in methods:
            d=train_arch(learned,name,histories[name])
            states[name]=install(d,states.get(name))
            assert d["cells"]<=16 and d["contacts"]<=48
            stage[name]=d
        log.append(stage)
    seen={}
    for i,(_,test) in enumerate(groups):
        old=list(seen)
        seen.update(test)
        for name,d in log[i].items():
            c=d["check"]=infer(d["network"],seen)
            prev=log[i-1][name]["check"] if i else {}
            d.update(full=all(v["ok"] for v in c.values()),
                     old=all(c[k]["ok"] for k in old),new=all(c[k]["ok"] for k in test),
                     loss=sum(prev[k]["ok"] and not c[k]["ok"] for k in old),
                     gain=sum(not prev[k]["ok"] and c[k]["ok"] for k in old))
            if i==len(groups)-1:
                d["one_line"]=[infer(d["network"],seen,a) for a in t["ports"]]
    return dict(log=log)


def report(group):
    rows=read_all(group)
    totals,flags,delays={},{},{}
    for r in rows:
        for i,stage in enumerate(r["log"]):
            for name,d in stage.items():
                key=f"{i+1:02}-"+name
                c=totals.setdefault(key,Counter())
                flags.setdefault(key,[]).append(d["full"])
                for k in ("accepted","full","old","new","loss","gain","allocations","probes",
                          "edits","cost","feeds","cells","contacts","relays"):
                    c[k]+=int(d[k])
                for v in d["check"].values():
                    for k in ("ok","miss","false","silent","conflict","outside"):
                        c[k]+=int(v[k])
                    if v["ok"]:
                        delays.setdefault(key,[]).append(v["first"]-80)
                for j,test in enumerate(d.get("one_line",[])):
                    c[f"one{j+1:02}"]+=sum(v["ok"] for v in test.values())
    for k,c in totals.items():
        print(k,*c.values())
    print(*totals["04-dual"])
    for name in ("bank","dual"):
        c=sum([v for k,v in totals.items() if k.endswith(name)],Counter())
        print(name,{k:c[k] for k in ("allocations","probes","edits","cost","feeds","loss","gain")})
    medians={k:float(np.median(v)) for k,v in delays.items()}
    print(medians)
    finish(group,dict(totals=totals,flags=flags,medians=medians),[("04-dual","04-bank")])


if __name__=="__main__":
    report(sys.argv[1])
