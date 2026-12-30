"""Two packets with no segmentation cues, and the same two from rest."""
from collections import Counter
import sys
import numpy as np
from design import encode,pair
from levels import progressive
from net import voltage,paths_key,last
from firing import from_prediction
from report import finish,read_all

GAPS=(24,56,84)
MODES=("bank","dual")
DEADLINE=80


def cases(t):
    a,b=t["order"][:2]
    for gap in GAPS:
        for i,j in ((a,a),(a,b),(b,a)):
            for y in (1,-1):
                for z in (y,-y):
                    for noise in (False,True):
                        x=encode(t,pair(t,i,y),30)
                        w=encode(t,pair(t,j,z),last(x)+gap,noise)
                        joined={k:x[k]+w[k] for k in x}
                        assert all(ts[-1]<780 and all(h-l>20 for l,h in zip(ts,ts[1:]))
                                   for ts in joined.values())
                        assert last(x)+DEADLINE<last(w)
                        meta=dict(gap=gap,edges=[i,j],truth=[y,z],noise=noise,
                                  ends=[last(x),last(w)],spacing=w[next(iter(w))][0]-last(x))
                        yield meta,(x,w,joined)


def events(models,x,cache):
    result=[]
    for m in models:
        paths=m["paths"]
        subset=tuple((a,tuple(x[a])) for a in sorted({p[0] for p in paths}))
        key=paths_key(paths),m["theta"],subset
        if key not in cache:
            _,out=from_prediction(voltage(paths,x),m["theta"])
            cache[key]=np.flatnonzero(np.diff(out,prepend=0)>0).tolist()
        result.append(cache[key])
    return result


def transmit(lower,hidden):
    data={m["label"]:ts for m,ts in zip(lower,hidden,strict=True)}
    assert len(data)==len(lower)
    if any((ts and ts[-1]>780) or any(b-a<=20 for a,b in zip(ts,ts[1:]))
           for ts in data.values()):
        return None
    return dict(sorted(data.items()))


def response(network,x,cache):
    lower=network["lower"]
    hidden=events(lower,x,cache)
    z=transmit(lower,hidden) if lower else x
    observed=None if z is None else events(network["upper"],z,cache)
    return dict(hidden=hidden,ticks=observed)


def assess(upper,meta,records):
    assert len(records) in (1,2)
    if any(r["ticks"] is None for r in records):
        return dict(ok=False,relaxed=False,invalid=True)
    windows=[[],[]]
    extra=[]
    for j,r in enumerate(records):
        for m,ts in zip(upper,r["ticks"],strict=True):
            for tick in ts:
                for i,end in enumerate(meta["ends"]):
                    if (len(records)==1 or i==j) and end<=tick<=end+DEADLINE:
                        windows[i].append((m["label"],tick-end))
                        break
                else:
                    extra.append(tick)
    result=[]
    for y,spikes in zip(meta["truth"],windows,strict=True):
        hits=[d for z,d in spikes if y==z]
        wrong=sum(y!=z for z,d in spikes)
        result.append(dict(hit=len(hits),wrong=wrong,delay=min(hits,default=-1)))
    clean=not extra and all(not w["wrong"] and w["hit"] for w in result)
    return dict(ok=clean and all(w["hit"]==1 for w in result),relaxed=clean,
                invalid=False,windows=result,outside=extra)


def stream(t):
    data=progressive(t)
    cache={}
    final=data["log"][-1]
    result=data["stream"]=[]
    for meta,signals in cases(t):
        row=dict(meta=meta)
        for name in MODES:
            net=final[name]["network"]
            probes=[response(net,x,cache) for x in signals]
            row[name]=dict(probes=probes,reset=assess(net["upper"],meta,probes[:2]),
                           flow=assess(net["upper"],meta,probes[2:]))
        result.append(row)
    assert len(result)==72
    return data


def accumulate(c,v):
    c["pairs"]+=1
    for field in ("ok","relaxed","invalid"):
        c[field]+=int(v[field])
    if not v["invalid"]:
        c["extra"]+=len(v["outside"])
        c["outside"]+=int(bool(v["outside"]))
        for key,w in zip(("first","second"),v["windows"],strict=True):
            c[key+"_ok"]+=int(w["hit"]==1 and not w["wrong"])
            c[key+"_miss"]+=int(w["hit"]==0)
            c[key+"_wrong"]+=int(w["wrong"]>0)
            c[key+"_conflict"]+=int(w["wrong"]>0 and w["hit"]>0)
            c[key+"_duplicates"]+=max(0,w["hit"]-1)


def report(group):
    totals,flags,detail,delays={},{},{},{}
    for r in read_all(group):
        for name in MODES:
            d=r["log"][-1][name]
            for gap in GAPS:
                chosen=[row for row in r["stream"] if row["meta"]["gap"]==gap]
                assert len(chosen)==24
                for condition in ("flow","reset"):
                    key=f"{name}-{condition}-{gap:02}"
                    c=totals.setdefault(key,Counter())
                    c["admit"]+=int(d["accepted"])
                    c["cold"]+=int(d["full"])
                    full=all(row[name][condition]["ok"] for row in chosen)
                    c["full"]+=int(full)
                    flags.setdefault(key,[]).append(full)
                    for row in chosen:
                        v=row[name][condition]
                        meta=row["meta"]
                        accumulate(c,v)
                        edge="repeat" if len(set(meta["edges"]))==1 else "switch"
                        sign="keep" if len(set(meta["truth"]))==1 else "reverse"
                        kind="noise" if meta["noise"] else "exact"
                        sub=key+"-"+edge+"-"+sign+"-"+kind
                        accumulate(detail.setdefault(sub,Counter()),v)
                        if v["ok"]:
                            delays.setdefault(key,[]).append([w["delay"] for w in v["windows"]])
    for k,c in totals.items():
        print(k,*c.values())
    print(*next(iter(totals.values())))
    latency={k:np.median(v,axis=0).tolist() for k,v in delays.items()}
    print(latency)
    finish(group,dict(totals=totals,flags=flags,detail=detail,latency=latency),
           [("bank-flow-24","bank-reset-24")])


if __name__=="__main__":
    report(sys.argv[1])
