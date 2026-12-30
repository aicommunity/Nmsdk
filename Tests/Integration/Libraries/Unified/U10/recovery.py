"""Exhaustive grid for the fixed two-path U10.01 neuron."""
import json
from pathlib import Path
import sys
from firing import spikes
from physical import NO
from cascade import Queue
from matching import score

model=dict(paths=[(1,0,1,1,1),(2,0,1,1,1)],theta=.02)


def series():
    yield "rest",[(0,{1:[],2:[]},[]),(1,{1:[30],2:[]},[47])]
    for separate in (True,False):
        for history in (0,80,180):
            group=[]
            prefix=[230-history] if history else []
            for gap in range(1 if separate else 21,521):
                data={1:prefix+[230],2:[]}
                data[2 if separate else 1].append(230+gap)
                group.append((gap,data,[t+17 for t in prefix+[230,230+gap]]))
            yield ("two" if separate else "one")+f"-{history:03}",group
    for n in (3,4):
        yield f"train{n:02}",[(g,{1:[30+j*g for j in range(n)],2:[]},
                                  [47+j*g for j in range(n)]) for g in range(21,241)]


def intervals(seq):
    runs=[]
    for x in seq:
        if not runs or runs[-1][1]+1!=x:
            runs.append([x,x])
        else:
            runs[-1][1]=x
    return runs


def run():
    data={}
    for name,group in series():
        rows=[]
        for gap,x,target in group:
            y=spikes((model["paths"],NO),x,model["theta"])
            s=score([target],[y])
            rows.append(dict(gap=gap,want=target,got=y,**s))
        print(name,len(rows),"count, ok, exact",*[intervals(
            r["gap"] for r in rows if cond(r)) for cond in (
                lambda r:len(r["got"])==len(r["want"]),lambda r:r["ok"],lambda r:r["exact"])])
        data[name]=rows
    with Path("work/part01.json").open("x") as f:
        json.dump(data,f)


def replay(action,group):
    data=json.loads(Path("work/part01.json").read_text())
    q=Queue()
    checks=[]
    for name,batch in series():
        rows=data[name]
        use={0,len(batch)-1}
        for j,r in enumerate(rows):
            if r["gap"]%50==0:
                use.add(j)
            signature=lambda v:(len(v["got"]),v["ok"],v["exact"])
            if j and signature(r)!=signature(rows[j-1]):
                use.update((j-1,j))
        for j in sorted(use):
            checks.append((q.add(model,batch[j][1]),rows[j]["got"]))
    q.verify(action,group)
    if action=="verify":
        assert q.ticks([k for k,y in checks])==[y for k,y in checks]


if __name__=="__main__":
    if len(sys.argv)==1:
        run()
    else:
        replay(*sys.argv[1:])
