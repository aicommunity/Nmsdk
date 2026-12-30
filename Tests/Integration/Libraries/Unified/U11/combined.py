"""Join the frozen U10 recognizer and U11 readout with no teacher signal."""
from collections import Counter
import sys
import time
from functools import lru_cache
from cases11 import MID,OUT,readcases
from coupled import bank,route,inputs as routes,grade,classify,ordered
from stream import events
from net import potential
from output import valid
from markers import packet,SLOTS,detector
from learn11 import training,desired,batch
from wiring import fit,response,state
from study10 import save,read,finish

SINGLE=("inside","outside","stretch")
PAIRS=("pair","reverse","repeat","late","crowded")
PARTS=SINGLE+PAIRS+("quiet",)


def tests(t):
    for p,x,truth,ends in routes(t):
        if p=="standard":
            # Cross every direction record with every sensor value.
            for name,ds in (("inside",MID),("outside",OUT)):
                a=t["onset"]+t["offset"]
                for i,d in enumerate(ds):
                    yield name,x,truth,ends,[d],[a],[a+d],ds[(i+1)%len(ds)]
        elif p=="stretch":
            a=t["onset"]+t["offset"]
            yield p,x,truth,ends,[72],[a],[a+72],56
        elif p.startswith("pair"):
            a=30+t["offset"]
            start2=ends[0]+int(p[-2:])
            for late in ([False,True] if p=="pair56" else [False]):
                u=ends[1]-88 if late else start2+t["offset"]
                name="late" if late else ("pair" if p=="pair56" else "crowded")
                yield name,x,truth,ends,[56,88],[a,u],[a+56,u+88],None
                if name=="pair":
                    yield "reverse",x,truth,ends,[88,56],[a,u],[a+88,u+56],None
                    yield "repeat",x,truth,ends,[56,56],[a,u],[a+56,u+56],None
        elif p=="quiet":
            yield p,x,truth,ends,[],[],[],None


@lru_cache(maxsize=256)
def continuous(aa,bb):
    x={1:aa,2:bb}
    models=[detector(k) for k in SLOTS]
    observations=events(models,x,{})
    return tuple(sorted((tick,index) for index,ts in enumerate(observations) for tick in ts))


def sense(aa,bb):
    if len(aa)==1:
        return packet(aa[0],bb[0])
    return continuous(tuple(aa),tuple(bb))


def switches(starts,signals,firsts,mode):
    # At equal ticks a new sensor A is handled first, then the code,
    # then the recognizer. An update does not retract a previous discharge.
    actions=[(tick,0,0) for tick in firsts]+[(t,1,i) for t,i in signals]
    actions.extend((t,2,c) for t,c in starts)
    latched=-1
    pending=[]
    out=[]
    for tick,op,i in sorted(actions):
        if op==0:
            pending=[]
            if mode=="wait":
                latched=-1
        elif op==1:
            if mode!="first" or latched<0:
                latched=i
            if mode=="wait":
                out.extend((tick,c,i) for c in pending)
                pending=[]
        elif latched>=0:
            out.append((tick,i,latched))
        elif mode=="wait":
            pending.append(i)
    return out


def trigger(net,starts,signals,aa,mode="latest",audit=None):
    if any(not valid([t for t,k in starts if k==c]) for c in (0,1)):
        return None
    return response(net,switches(starts,signals,aa,mode),audit)


def target(t,rule,starts,ds):
    out=[[],[]]
    for (tick,c),d in zip(starts,ds,strict=True):
        out[c].extend(tick+v for v in desired(t,c,d,rule))
    return [sorted(line) for line in out]


def signed(events):
    return [(tick,ordered(y)) for tick,y in events]


def evaluate(t):
    begin=time.process_time()
    potential.cache_clear()
    steps=bank(t)
    models=steps[-1]["network"]["upper"]
    trained={str(rule):fit(training(t,rule)) for rule in (1,2)}
    train_cpu=time.process_time()-begin
    cache={}
    rows=[]
    for part,x,truth,ends,ds,aa,bb,other in tests(t):
        obs=events(models,x,cache)
        signals=sense(aa,bb)
        pulses=route(models,obs)
        actual=signed(pulses)
        # Compute both live circuits before constructing targets or time windows.
        outputs={key:trigger(d["net"],actual,signals,aa) for key,d in trained.items()}
        rec,_,ideal,timed=classify(pulses,truth,ends)
        ideal,timed=signed(ideal),signed(timed)
        answers={}
        for key,d in trained.items():
            rule=int(key)
            net=d["net"]
            want=target(t,rule,ideal,ds)
            recorded=dict(actual=outputs[key],ideal=trigger(net,ideal,signals,aa),
                          timed=trigger(net,timed,signals,aa))
            if part in PAIRS:
                for m in ("first","wait"):
                    recorded[m]=trigger(net,actual,signals,aa,m)
            if part in SINGLE:
                a,b=aa[0],bb[0]
                recorded["memory"]=state(net,actual,a,b)
                recorded["reset"]=state(net,actual,a,b,True)
                recorded["swapped"]=trigger(net,actual,packet(a,a+other),aa)
            result={}
            for name,got in recorded.items():
                stat=grade(want,got)
                if rec["class_ok"] and ends:
                    own=target(t,rule,actual,ds)
                    v=grade(own,got)
                    stat.update(relative_n=1,relative_ok=v["ok"],relative_exact=v["exact"])
                    if name=="swapped":
                        alt=grade(target(t,rule,actual,[other]),got)
                        stat["donor"]=alt["ok"]
                if name=="wait" and rec["class_ok"]:
                    issued=switches(actual,signals,aa,"wait")
                    shifts=[k-t0 for (k,c,slot),(t0,v) in zip(issued,actual)]
                    stat["issued_count"]=len(issued)
                    stat["effective_n"]=1
                    stat["effective_ok"]=0
                    if len(issued)==len(actual) and all(ch==u for (k,ch,i),(t0,u) in zip(issued,actual)):
                        assert all(x>=0 for x in shifts)
                        reference=target(t,rule,[(k,c) for k,c,slot in issued],ds)
                        stat["effective_ok"]=grade(reference,got)["ok"]
                        stat["wait_sum"]=sum(shifts)
                        stat["delayed"]=sum(x>0 for x in shifts)
                result[name]=dict(got=got,score=stat)
            answers[key]=dict(target=want,modes=result)
        rows.append(dict(part=part,truth=truth,ds=ds,ends=ends,aa=aa,bb=bb,other=other,
                         observed=obs,signals=signals,rec=rec,answers=answers,
                         starts=dict(actual=actual,ideal=ideal,timed=timed)))
    return dict(steps=steps,models=trained,rows=rows,train_cpu=train_cpu)


def work(job):
    g,t,_=job
    save(g,t,evaluate(t))


def report(g):
    flags,totals,classes={}, {}, {}
    expense=Counter()
    for t in readcases(g):
        saved=read(g,t["i"])
        expense["train_cpu"]+=saved["train_cpu"]
        expense["accepted_steps"]+=sum(d["accepted"] for d in saved["steps"])
        expense["bank_probes"]+=sum(d["probes"] for d in saved["steps"])
        expense["calibrations"]+=sum(d["cost"] for d in saved["steps"])
        for k in ("cells","contacts","relays"):
            expense[k]+=saved["steps"][-1][k]
        for key,d in saved["models"].items():
            expense[key+"accepted"]+=d["accepted"]
            expense.update({key+"-"+k:v for k,v in d["cost"].items()})
        for p,n in zip(PARTS,(48,32,16,4,4,4,4,4,1),strict=True):
            rows=[r for r in saved["rows"] if r["part"]==p]
            assert len(rows)==n
            c=classes.setdefault(p,Counter())
            c["full"]+=int(all(r["rec"]["class_ok"] for r in rows))
            for r in rows:
                c.update(r["rec"])
            for key,d in saved["models"].items():
                for mode in rows[0]["answers"][key]["modes"]:
                    k=key+"-"+p+"-"+mode
                    outcomes=[r["answers"][key]["modes"][mode]["score"] for r in rows]
                    dest=totals.setdefault(k,Counter())
                    for outcome in outcomes:
                        dest.update(outcome)
                    full=d["accepted"] and all(z["ok"] for z in outcomes)
                    flags.setdefault(k,[]).append(bool(full))
                    dest["full"]+=int(full)
                    dest["n"]+=n
    print("cost",expense)
    for p,c in classes.items():
        print(p,"class",c["full"],c["class_ok"],c["absent"],c["multiple"],c["wrong"])
        for mode in ("ideal","actual","first","wait"):
            k="2-"+p+"-"+mode
            if k in totals:
                print(mode,*[totals[k][v] for v in ("n","full","ok","exact","relative_n","relative_ok","invalid")])
    finish(g,dict(totals=totals,flags=flags,classes=classes,expense=expense),
        [(key+"-inside-actual",key+"-inside-ideal") for key in ("1","2")])


if __name__=="__main__":
    batch(*sys.argv[1:],rule=0,fn=work)
    report(sys.argv[1])
