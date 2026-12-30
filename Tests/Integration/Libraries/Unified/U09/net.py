"""Shared mechanics. No evaluation example enters propose or calibrate."""
from pathlib import Path
from functools import lru_cache
import ctypes as C
import numpy as np
from physical import predict,NO,first,last,TOL
from presented import train
from local import vector
from firing import from_prediction

lib=C.CDLL(str(Path(__file__).with_name("sequence.so").resolve()))
lib.admit.argtypes=[C.c_int,C.POINTER(C.c_double)]
lib.admit.restype=C.c_double
lib.pool_paths.argtypes=[C.c_int,C.POINTER(C.c_int)]
lib.pool_paths.restype=C.c_int


def paths_key(paths):
    return tuple(map(tuple,paths))


def pool(blocks):
    pairs=[(a,d) for paths in blocks for a,lag,l,c,d in paths]
    raw=vector([i for k in pairs for i in k])
    n=lib.pool_paths(len(pairs),raw)
    assert n>0
    return [(raw[2*j],raw[2*j+1]-1,1,1,raw[2*j+1]) for j in range(n)]


def blank(x):
    return {a:[] for a in x}


@lru_cache(maxsize=2400)
def potential(paths,key):
    return predict((paths,NO),dict(key))


def voltage(paths,x):
    return potential(paths_key(paths),tuple((a,tuple(x[a])) for a in sorted({p[0] for p in paths})))


def calibrate(paths, positives, negatives):
    """Use a strict margin against silence, early activity and every requested rejection."""
    if not positives:
        raise ValueError("no demonstration")
    peaks=[]
    for x in positives:
        t=last(x)
        v=voltage(paths,x)
        peaks.append((1,float(v[t:t+501].max()),float(max(v[:t].max(),v[t+501:].max()))))
    for x in [*negatives,blank(positives[0])]:
        peaks.append((0,float(voltage(paths,x).max()),0.))
    flat=[z for p in peaks for z in p]
    theta=lib.admit(len(peaks),(C.c_double*len(flat))(*flat))
    lo=max(max(p[2] if p[0] else p[1] for p in peaks),0.)
    hi=min(p[1] for p in peaks if p[0])
    mid=.5*lo+.5*hi
    assert theta==(mid if lo+TOL<mid<hi-TOL else 0.)
    return dict(paths=paths,theta=theta,lo=lo,hi=hi,peaks=peaks)


def fit_one(paths,key,teach):
    x,y=teach[key]
    return dict(calibrate(paths,[x],[v for k,(v,z) in teach.items() if k!=key]),label=y,key=key)


def specs(teach):
    return {k:train(x) for k,(x,y) in teach.items()}


def expense(history):
    return dict(probes=sum(map(len,history.values())),allocations=len(history),
                edits=sum(a[-1]!=b[-1] for h in history.values() for x,z in zip(h,h[1:])
                          for a,b in zip(x,z,strict=True)))


def resources(models):
    paths=[p for m in models for p in m["paths"]]
    return dict(cells=len(models),contacts=len(paths),relays=sum(p[-1] for p in paths))


def observe(models,x):
    return [first(voltage(m["paths"],x),m["theta"]) for m in models]


def classify(models,ticks,truth,end):
    active=[(m["label"],tick) for m,tick in zip(models,ticks,strict=True) if tick>=0]
    wrong=any(y!=truth for y,tick in active)
    hit=any(y==truth and end<=tick<=end+500 for y,tick in active)
    bad_time=any(not end<=tick<=end+500 for y,tick in active)
    conflict=len({y for y,tick in active})>1
    return dict(ok=hit and not wrong and not bad_time,miss=not hit,false=wrong,
                conflict=conflict,silent=not active,outside=bad_time,
                first=min((tick for y,tick in active),default=-1),ticks=ticks)


def evaluate(models,records):
    assert all(m["theta"]>0 for m in models)
    return {k:classify(models,observe(models,x),y,last(x)) for k,(x,y) in records.items()}


def expansion(method,steps,history,previous):
    teach={k:r for block in steps for k,r in block.items()}
    new=steps[-1]
    proposal=[]
    if method in ("last","fixed"):
        if method=="fixed":
            proposal.extend(previous)
        proposal.extend(fit_one(history[k][-1],k,new) for k in new)
        checked=proposal[-len(new):]
    elif method=="bank":
        checked=proposal=[fit_one(history[k][-1],k,teach) for k in teach]
    elif method=="union":
        for label in (1,-1):
            combined=pool([history[k][-1] for k,(x,y) in teach.items() if y==label])
            m=calibrate(combined,[x for x,y in teach.values() if y==label],
                        [x for x,y in teach.values() if y!=label])
            proposal.append(dict(m,label=label,key="pos" if label==1 else "neg"))
        checked=proposal
    else:
        raise ValueError(method)
    accepted=all(m["theta"]>0 for m in proposal)
    return dict(accepted=accepted,proposal=proposal,
                cost=sum(len(m["peaks"]) for m in checked),
                models=proposal if accepted else previous)


def sequential(episodes):
    # First freeze all snapshots. Only then open the control records.
    log,history=[],{}
    methods=("last","union","fixed","bank")
    states={name:[] for name in methods}
    batches=[]
    for teach,_ in episodes:
        batches.append(teach)
        history.update(specs(teach))
        stage={}
        for name in methods:
            r=expansion(name,batches,history,states[name])
            states[name]=r["models"]
            stage[name]=r
        log.append(stage)
    seen={}
    for j,((_,test),stage) in enumerate(zip(episodes,log,strict=True)):
        old=list(seen)
        seen.update(test)
        for name,r in stage.items():
            r["check"]=evaluate(r["models"],seen)
            r["full"]=all(x["ok"] for x in r["check"].values())
            r["new"]=all(r["check"][k]["ok"] for k in test)
            r["old"]=all(r["check"][k]["ok"] for k in old)
            before=log[j-1][name]["check"] if j else {}
            r["loss"]=sum(before[k]["ok"] and not r["check"][k]["ok"] for k in old)
            r["gain"]=sum(not before[k]["ok"] and r["check"][k]["ok"] for k in old)
            r.update(resources(r["models"]))
    return dict(log=log,history=history,expense=expense(history))
