"""Prespecified tests of ordered interval-to-response paths at known starts."""
from collections import Counter
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from cases11 import TRAIN,MID,OUT,readcases
from markers import packet
from wiring import fit,run,state
from study10 import save,read,finish
from matching import score

METHODS=("events","memory","fixed","nearest","copy","formula")
REGIONS={"inside":MID,"outside":OUT}


def desired(t,ch,d,rule):
    # For demonstration and comparison only.
    delta=d if rule==1 else 2*d+t["bias"]
    return [t["first"]+7*ch+j*delta for j in range(3)]


def training(t,rule):
    return [[(t["offset"],t["offset"]+d,desired(t,ch,d,rule)) for d in TRAIN] for ch in range(2)]


def placed(ch,seq,start):
    y=[[],[]]
    y[ch]=[start+v for v in seq]
    return y


def reference(training,ch,start,a,b):
    # Explicit numerical baselines have more information than the circuit.
    known={y-x:seq for x,y,seq in training[ch]}
    keys=sorted(known)
    d=b-a
    neighbors=known[min(keys,key=lambda k:(abs(k-d),k))]
    first=known[keys[0]][0]
    direct=[first+j*d for j in range(3)]
    def linear(i):
        low,high=keys[0],keys[-1]
        return round(known[low][i]+(d-low)*(known[high][i]-known[low][i])/(high-low))
    predicted=[linear(i) for i in range(3)]
    return {m:placed(ch,seq,start) for m,seq in (
        ("fixed",known[keys[1]]),("nearest",neighbors),("copy",direct),("formula",predicted))}


def inputs(t):
    for group,ds in REGIONS.items():
        for j,d in enumerate(ds):
            other=ds[(j+1)%len(ds)]
            for ch in (0,1):
                for a,start in ((t["offset"]+17,420),(t["offset"]+49,420),(240-d,460)):
                    yield group,d,other,ch,a,start


def assess(t,rule,model,examples):
    net=model["net"]
    rows=[]
    for group,d,other,ch,a,start in inputs(t):
        starts=[(start,ch)]
        b=a+d
        spikes=packet(a,b)
        donor=packet(a,a+other)
        got=dict(events=run(net,starts,spikes),memory=state(net,starts,a,b))
        got.update(reference(examples,ch,start,a,b))
        target=placed(ch,desired(t,ch,d,rule),start)
        expected=placed(ch,desired(t,ch,other,rule),start)
        swap=run(net,starts,donor)
        clear=state(net,starts,a,b,True)
        mute=run(net,starts,())
        wrong=run(net,[(start,1-ch)],spikes)
        assert clear==mute==run(net,[],spikes)==[[],[]]
        outcomes={k:score(target,v) for k,v in got.items()}
        control=dict(donor=score(expected,swap)["ok"],original=score(target,swap)["ok"],
                     reset=score(target,clear)["ok"],wrong=score(target,wrong)["ok"])
        rows.append(dict(group=group,d=d,ch=ch,a=a,start=start,events=spikes,want=target,
                         got=got,scores=outcomes,control=control,swap=swap,wrong=wrong))
    return rows


def compute(t,rule):
    examples=training(t,rule)
    begin=time.process_time()
    model=fit(examples)
    cpu=time.process_time()-begin
    return dict(model=model,cpu=cpu,rule=rule,rows=assess(t,rule,model,examples))


def worker(job):
    g,t,rule=job
    save(g,t,compute(t,rule))


def batch(g,jobs,rule,fn=worker):
    Path("work",g).mkdir()
    with Pool(int(jobs)) as pool:
        pool.map(fn,[(g,t,rule) for t in readcases(g)])


def summarize(g,rule,checks=None):
    totals,flags={},{}
    controls={p:Counter() for p in REGIONS}
    cost=Counter()
    for t in readcases(g):
        saved=read(g,t["i"])
        d=saved["model"]
        cost.update(d["cost"])
        cost["accepted"]+=d["accepted"]
        cost["cpu"]+=saved["cpu"]
        if checks is not None:
            cost.update(checks(t,saved))
        for group,ds in REGIONS.items():
            rows=[r for r in saved["rows"] if r["group"]==group]
            assert len(rows)==len(ds)*6
            for r in rows:
                controls[group].update(r["control"])
            for mode in METHODS:
                key=group+"-"+mode
                c=totals.setdefault(key,Counter())
                usable=d["accepted"] or mode not in ("events","memory")
                for r in rows:
                    s=r["scores"][mode]
                    c.update(s)
                    c["n"]+=1
                    if usable:
                        c["admitted"]+=1
                        c["admitted_ok"]+=s["ok"]
                full=usable and all(r["scores"][mode]["ok"] for r in rows)
                flags.setdefault(key,[]).append(bool(full))
                c["full"]+=int(full)
    print("cost",dict(cost))
    print("controls",controls)
    for k,c in totals.items():
        print(k,*(c[j] for j in ("full","n","ok","exact","miss","extra","interval_error")))
    comparisons=["nearest","copy"] if rule==1 else ["copy","formula"]
    finish(g,dict(totals=totals,flags=flags,cost=cost,controls=controls),
           [("inside-events","inside-"+k) for k in comparisons])


if __name__=="__main__":
    batch(*sys.argv[1:],rule=1)
    summarize(sys.argv[1],1)
