"""Attach a frozen U09 bank to a learned two-line output. No gate at inference."""
from collections import Counter
import sys
import time
from cases10 import classes,readcases
from design import encode,pair,episodes
from levels import train_arch,install
from stream import events
from net import last,potential
from output import learn,launch
from matching import score
from study10 import run,save,read,finish

WAYS=("parallel","record")
MODES=("ideal","timed","actual")
PARTS=("standard","stretch","stress","pair24","pair56","quiet")


def inputs(t):
    for edge in t["order"]:
        for y in (1,-1):
            positions=pair(t,edge,y)
            for noisy in (False,True):
                x=encode(t,positions,t["onset"],noisy)
                yield "standard",x,[y],[last(x)]
            for delta in (-10,10):
                x=encode(t,positions,t["onset"])
                for ts in x.values():
                    ts[-1]+=delta
                yield "stretch",x,[y],[last(x)]
                # Opposed displacement of intermediate fronts. The
                # underlying positions stay on their side of the midpoint.
                x=encode(t,positions,t["onset"],False,(2*delta,-2*delta))
                yield "stress",x,[y],[last(x)]
    a,b=t["order"][:2]
    for gap in (24,56):
        for y in (1,-1):
            for edge,z in ((a,y),(b,-y)):
                x=encode(t,pair(t,a,y),30)
                w=encode(t,pair(t,edge,z),last(x)+gap)
                yield "pair"+str(gap),{k:x[k]+w[k] for k in x},[y,z],[last(x),last(w)]
    yield "quiet",{k:[] for k in sorted(t["ports"])},[],[]


def bank(t):
    history,teach,steps={}, {}, []
    active=None
    for block,test in episodes(t):
        teach.update(block)
        d=train_arch(teach,"bank",history)
        active=install(d,active)
        steps.append(d)
    return steps


def ordered(y):
    return int(y==-1)


def channels(pulses):
    return [sorted(t for t,y in pulses if y==sign) for sign in (1,-1)]


def route(models,observed):
    return sorted((t,m["label"]) for m,ts in zip(models,observed,strict=True) for t in ts)


def target(labels,events):
    return [sorted(t+delta for t,y in events for delta in labels[ordered(y)][j])
            for j in (0,1)]


def classify(pulses,truth,ends):
    # This window is for scoring and the timed diagnostic only.
    windows=[[(t,y) for t,y in pulses if end<=t<=end+80] for end in ends]
    outside=len(pulses)-sum(map(len,windows))
    c=Counter(outside=outside,packets=len(ends),pulses=len(pulses))
    ideal,timed=[],[]
    for end,y,w in zip(ends,truth,windows,strict=True):
        ideal.append((end+22,y))
        if w:
            timed.append((w[0][0],y))
            c["start_abs"]+=abs(w[0][0]-end-22)
            c["starts"]+=1
        c["absent"]+=int(not w)
        c["multiple"]+=int(len(w)>1)
        c["wrong"]+=int(any(z!=y for tick,z in w))
        c["conflict"]+=int(len({z for tick,z in w})>1)
        c["right"]+=int(len(w)==1 and w[0][1]==y)
    c["class_ok"]=int(not outside and c["right"]==len(ends))
    return c,dict(ideal=channels(ideal),timed=channels(timed),actual=channels(pulses)),ideal,timed


def grade(want,got):
    if got is None:
        return dict(ok=0,exact=0,invalid=1)
    s=score(want,got)
    s["invalid"]=0
    s["firsts"]=sum(int(bool(a and b)) for a,b in zip(want,got,strict=True))
    same=[(a,b) for a,b in zip(want,got,strict=True) if a and len(a)==len(b)]
    s["lasts"]=len(same)
    s["last_error"]=sum(abs(a[-1]-b[-1]) for a,b in same)
    s["unfinished"]=sum(len(a)>len(b) for a,b in zip(want,got,strict=True))
    return s


def evaluate(t):
    potential.cache_clear()
    start=time.process_time()
    steps=bank(t)
    models=steps[-1]["network"]["upper"]
    labels=classes(t)
    generators={m:learn(labels,m) for m in WAYS}
    train_cpu=time.process_time()-start
    rows=[]
    cache={}
    for part,x,truth,ends in inputs(t):
        observed=events(models,x,cache)
        pulses=route(models,observed)
        # Actual outputs are computed before assigning any time windows,
        # without the reference sequence, end markers or the true classes.
        actual={m:launch(d["net"],channels(pulses)) for m,d in generators.items()}
        c,starts,ideal,timed=classify(pulses,truth,ends)
        want=target(labels,ideal)
        reference=target(labels,timed) if c["class_ok"] and ends else None
        responses={}
        for m,d in generators.items():
            responses[m]={}
            for mode in MODES:
                got=actual[m] if mode=="actual" else launch(d["net"],starts[mode])
                result=grade(want,got)
                if reference is not None and mode=="actual":
                    local=grade(reference,got)
                    result.update(relative_ok=local["ok"],relative_exact=local["exact"],
                                  relative_n=1,relative_first=local.get("first_error",0))
                responses[m][mode]=dict(got=got,score=result)
        rows.append(dict(part=part,truth=truth,ends=ends,detectors=observed,starts=starts,
                         want=want,recognition=c,responses=responses))
    return dict(steps=steps,generators=generators,train_cpu=train_cpu,rows=rows)


def work(job):
    g,t=job
    save(g,t,evaluate(t))


def report(g):
    totals,flags,recognition,cost={},{},{},Counter()
    for t in readcases(g):
        data=read(g,t["i"])
        last_stage=data["steps"][-1]
        cost["learning_cpu"]+=data["train_cpu"]
        cost["admissions"]+=sum(int(d["accepted"]) for d in data["steps"])
        cost["recognition_probes"]+=sum(d["probes"] for d in data["steps"])
        cost["recognition_cal"]+=sum(d["cost"] for d in data["steps"])
        for k in ("cells","contacts","relays"):
            cost["bank_"+k]+=last_stage[k]
        for k in ("cells","paths","relays","probes","accepted"):
            cost[k]+=data["generators"]["parallel"][k]
        for p in PARTS:
            rows=[r for r in data["rows"] if r["part"]==p]
            assert len(rows)==(4 if p.startswith("pair") else 1 if p=="quiet" else 16)
            rec=recognition.setdefault(p,Counter())
            for r in rows:
                rec.update(r["recognition"])
            rec["full"]+=int(all(r["recognition"]["class_ok"] for r in rows))
            for m in WAYS:
                for mode in MODES:
                    key=p+"-"+m+"-"+mode
                    c=totals.setdefault(key,Counter())
                    outcomes=[r["responses"][m][mode]["score"] for r in rows]
                    for s in outcomes:
                        c.update(s)
                    c["n"]+=len(outcomes)
                    ok=data["generators"][m]["accepted"] and all(s["ok"] for s in outcomes)
                    c["full"]+=int(ok)
                    flags.setdefault(key,[]).append(bool(ok))
    print("cost",dict(cost))
    for p,r in recognition.items():
        print(p,"class",r["full"],r["class_ok"],r["absent"],r["multiple"],r["wrong"])
        for m in WAYS:
            print(m,*[tuple(totals[p+"-"+m+"-"+k][j] for j in
                ("full","n","ok","exact","invalid","relative_ok","relative_n")) for k in MODES])
    finish(g,dict(totals=totals,flags=flags,recognition=recognition,cost=cost),
           [("standard-parallel-actual","standard-parallel-ideal"),
            ("standard-parallel-timed","standard-parallel-actual")])


if __name__=="__main__":
    run(*sys.argv[1:],worker=work)
    report(sys.argv[1])
