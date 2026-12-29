"""Supplementary stationary-delay calculation. Each pair is now a training centre.

Use the measured pulse profiles and the V20 peak difference. This calculation
neither simulates the receiver nor estimates its recognition performance.
"""
from pathlib import Path
import csv
import json
import sys
import numpy as np
from settings import centers

ROOT = Path("work/series07")
DOMAIN = Path("domain")
X = np.arange(61, 480, dtype=np.int32)
Y = np.arange(101, 480, dtype=np.int32)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(name, result):
    with (DOMAIN/name).open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


def peak_difference():
    with (ROOT/"D01/growth.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))[-6:]
    peak = {}
    for r in rows:
        k = (int(r["d"]), int(r["s"]))
        t = int(r["peak_tick"])-int(r["a"])
        require(peak.setdefault(k, t)==t, "nonuniform peak delay")
    return peak[(25, 2)]-peak[(1, 1)]


def geometry(x, y, lag):
    inputs = np.stack([np.broadcast_to(z,x.shape) for z in [20,x,520,60,y,520]],axis=1)
    raw = 520-inputs-np.array([0,lag,0,0,lag,0], dtype=np.int32)
    return raw-raw.min(axis=1, keepdims=True)+1


def measured_shifts(code, x, y):
    delay = np.full((2,500,3),-1,dtype=np.int32)
    with (DOMAIN/f"stem{code}.tsv").open() as f:
        for record in csv.DictReader(f, delimiter="\t"):
            i = (12,73).index(int(record["address"]))
            m = int(record["middle"])
            bits = np.frombuffer(record["bits"].encode("ascii"),dtype=np.uint8)
            onsets = np.flatnonzero(np.diff(bits.astype(int),prepend=48)>0)
            require(len(bits)==1600 and len(onsets)==3 and (delay[i,m]<0).all(),"input scan")
            delay[i,m] = onsets-[(20,60)[i],m,520]
    shifts = np.concatenate((delay[0,x], delay[1,y]), axis=1)
    require(np.all(shifts>=0), "negative delay")
    return shifts


def simulate(rule, base, shifts, samples):
    count = len(base)
    clocks = np.zeros(count,dtype=np.int32)
    edits = np.zeros_like(clocks)
    steps = np.zeros_like(clocks)
    b = base.copy()
    histories = {name:[] for name in samples}
    for t in range(1,41):
        error = shifts+b-base-clocks[:,None]
        done = np.all(error==0,axis=1)
        for k,pos in samples.items():
            if not steps[pos]:
                histories[k].append([int(clocks[pos]),b[pos].tolist()])
        steps[done & (steps==0)] = t
        if done.all():
            break
        if rule == "C":
            signal = np.any(error>b-1, axis=1)
        else:
            signal = np.any((error>0) & (b==1), axis=1)
        clocks += signal
        if rule == "I":
            error -= signal[:,None]
        delta = -np.sign(error)
        delta[(delta==-1) & (b==1)] = 0
        if rule != "I":
            delta[signal] = 0
        edits += np.abs(delta).sum(axis=1).astype(np.int32)
        b += delta
        require(b.min()>=1 and b.max()<=641, "length limit")
    require((steps>0).all(), "budget exhausted")
    return clocks, b, steps, edits, histories


def summarize(steps, edits, shortest, mask):
    excess = edits-shortest
    n = int(mask.sum())
    if not n:
        return {"count":0}
    return dict(count=n, demonstrations=int(steps[mask].sum()), edits=int(edits[mask].sum()),
                shortest=int(shortest[mask].sum()), excess=int(excess[mask].sum()),
                avoidable=int((excess[mask]>0).sum()), maximum_excess=int(excess[mask].max()),
                min_steps=int(steps[mask].min()), max_steps=int(steps[mask].max()))


def calculate():
    x,y = [a.ravel() for a in np.meshgrid(X,Y,indexing="ij")]
    lag = peak_difference()
    base = geometry(x,y,lag)
    samples = {}
    for i in range(1,21):
        a,b = centers(i)[i]
        j, = np.flatnonzero((x==a)&(y==b))
        samples[f"{i:02d}"] = j
    result = dict(peak_difference=lag, pairs=len(x), profiles={}, overlaps={})
    arrays = {"x":x, "y":y, "initial":base}
    for code in ("12","16"):
        shifts = measured_shifts(code,x,y)
        optimum = np.maximum(0,(shifts+1-base).max(axis=1))
        goal = base+optimum[:,None]-shifts
        shortest = np.abs(goal-base).sum(axis=1)
        distance = np.abs(goal-base).max(axis=1)
        anchored = np.any((base==1)&(shifts==optimum[:,None]),axis=1)
        same = np.ptp(shifts,axis=1)==0
        masks = dict(all=np.ones(len(x),dtype=bool), initial=anchored, later=~anchored, equal=same)
        arrays["offset"+code],arrays["shifts"+code] = optimum,shifts
        info = result["profiles"][code] = {}
        for rule in "IBC":
            clock,b,steps,edits,records = simulate(rule,base,shifts,samples)
            require(np.array_equal(clock,optimum) and np.array_equal(b,goal), rule+" endpoint")
            require(np.all(edits>=shortest) and np.all((edits-shortest)%2==0),"edit count")
            if rule=="C":
                require(np.array_equal(edits,shortest) and np.all(steps==1+clock+distance),"reserve bound")
            if rule=="B":
                require(np.all(steps>=1+clock+distance),"separate steps lower bound")
                require(np.all(edits[anchored]==shortest[anchored]),"boundary path")
            arrays[rule+code+"edits"], arrays[rule+code+"steps"] = edits,steps
            info[rule] = {k:summarize(steps,edits,shortest,mask) for k,mask in masks.items()}
            for name,j in samples.items():
                result["overlaps"][rule+code+name] = dict(history=records[name], shifts=shifts[j].tolist(),
                                                            edits=int(edits[j]))
            print(code,rule,info[rule]["all"])
        info["comparisons"] = {}
        for u,v in (("I","B"),("I","C"),("B","C")):
            extra = arrays[u+code+"steps"]-arrays[v+code+"steps"]
            waste = arrays[u+code+"edits"]-arrays[v+code+"edits"]
            info["comparisons"][u+v] = dict(first_slower=int((extra>0).sum()),
                first_faster=int((extra<0).sum()), first_costlier=int((waste>0).sum()),
                first_cheaper=int((waste<0).sum()), same_speed_and_edits=int(((extra==0)&(waste==0)).sum()),
                max_extra=int(extra.max()), min_extra=int(extra.min()))
    with (DOMAIN/"domain.npz").open("xb") as f:
        np.savez_compressed(f,**arrays)
    write("domain.json", result)


def verify():
    theory = json.loads((DOMAIN/"domain.json").read_text())["overlaps"]
    native = json.loads((ROOT/"steps.json").read_text())["models"]
    require(set(theory)==set(native) and len(theory)==120,"overlap")
    for key,v in theory.items():
        w = native[key]
        require(w["converged"] and w["shifts"]==v["shifts"] and w["edits"]==v["edits"] and
                v["history"]==[[h["offset"],h["before"]] for h in w["history"]],key)
    summary = dict(ok=True,series=len(theory),steps=sum(len(v["history"]) for v in theory.values()))
    write("checked.json",summary)
    print(summary)


if __name__=="__main__":
    if sys.argv[1:]==["--verify"]:
        verify()
    elif len(sys.argv)==1:
        calculate()
    else:
        raise ValueError("unexpected option")
