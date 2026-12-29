"""Analytical cost of the two staged schedules for stationary integer delays.

A local step changes lengths. A clock step changes only the common offset.
For B, after s local steps, all currently necessary clock steps raise the
offset to H(s). Each path shortens until s+H(s) first reaches its delay.
"""
from pathlib import Path
import json
import sys
import numpy as np


def require(ok, text):
    if not ok:
        raise ValueError(text)


def infer(base, shifts):
    capacity = base-1
    demand = shifts-capacity
    clock = demand.max(axis=1).clip(min=0)
    goal = base-shifts+clock[:,None]
    require(goal.min()>=1 and goal.max()<=641, "infeasible optimum")
    minimum = np.abs(goal-base).sum(axis=1)
    distance = np.abs(goal-base).max(axis=1)
    # First s with s+H(s)>=delay. H is computed directly from the initial
    # state, independently of the measured trajectory and simulation loop.
    removed = np.zeros_like(base)
    waits = np.zeros_like(clock)
    for s in range(int(shifts.max())+1):
        H = np.maximum(0,np.where(capacity<=s, demand, 0).max(axis=1))
        removed += (s+H[:,None]<shifts)
        # Once the first deletion phase ends, H(s) can still rise. For
        # each further rise a path may have to wait for permission to grow.
        active = (H<clock) & (shifts.min(axis=1)<=s+H)
        waits = np.where(active,np.maximum(waits,s+1+clock-H),waits)
    additions = removed+clock[:,None]-shifts
    require(additions.min()>=0 and np.all(removed<=capacity),"edit directions")
    cost = additions+removed
    boundary = 1+clock+np.maximum(waits,cost.max(axis=1))
    reserve = 1+clock+distance
    require(np.all(boundary>=reserve), "time bound")
    return dict(Bsteps=boundary, Bedits=cost.sum(axis=1), Csteps=reserve, Cedits=minimum,
                Badded=additions, Bremoved=removed, Cadded=(goal-base).clip(min=0),
                Cremoved=(base-goal).clip(min=0))


def domain():
    checked = {}
    with np.load("domain/domain.npz",allow_pickle=False) as data:
        for code in ("12","16"):
            result = infer(data["initial"],data["shifts"+code])
            for rule in "BC":
                for field in ("steps","edits"):
                    key=rule+code+field
                    require(np.array_equal(result[rule+field],data[key]),key)
            checked[code] = len(result["Bsteps"])
    print("Stationary formulae vs calculations",checked)
    with Path("domain/formula.json").open("x") as f:
        json.dump(checked,f,indent=2)
        f.write("\n")


def compare(ms):
    def series(k):
        return [v[k] for v in ms]
    return dict(trials=len(ms), demonstrations=sum(series("demonstrations")),
                low=min(series("demonstrations")),high=max(series("demonstrations")),
                additions=sum(series("added")),removals=sum(series("removed")),
                edits=sum(series("edits")), minimum=sum(series("shortest_edits")),
                extra=sum(series("excess_edits")), with_extra=sum(e>0 for e in series("excess_edits")),
                direction_changes=sum(series("direction_changes")))


def native(root):
    steps=json.loads((root/"steps.json").read_text())
    require(steps["ok"],"step audit")
    cases={}
    for key,v in steps["models"].items():
        if key[0]!="I":
            continue
        suffix=key[1:]
        trio={r:steps["models"][r+suffix] for r in "IBC"}
        require(all(m["direct"]==v["direct"] and m["shifts"]==v["shifts"] for m in trio.values()),key)
        result=infer(np.array([v["direct"]]),np.array([v["shifts"]]))
        for r in "BC":
            for k,field in (("edits","edits"),("steps","demonstrations"),
                            ("added","added_by_path"),("removed","removed_by_path")):
                require(result[r+k][0].tolist()==trio[r][field],r+suffix+" "+field)
        limiting=[j+1 for j,(b,d) in enumerate(zip(v["direct"],v["shifts"],strict=True))
                  if 1+d-b==v["offset"]]
        initial=any(v["direct"][j-1]==1 for j in limiting)
        same=len(set(v["shifts"]))==1
        cases[suffix]=dict(initial=initial,equal=same,limiting=limiting,offset=v["offset"],
                           demonstrations=[trio[r]["demonstrations"] for r in "IBC"],
                           edits=[trio[r]["edits"] for r in "IBC"],minimum=v["shortest_edits"])
    require(len(cases)==40,"matched cases")
    summary={}
    for group,keys in (("all",list(cases)),("prior",[k for k in cases if int(k[2:])<=12]),
                       ("new",[k for k in cases if int(k[2:])>12]),
                       ("initial",[k for k,v in cases.items() if v["initial"]]),
                       ("later",[k for k,v in cases.items() if not v["initial"]]),
                       ("equal",[k for k,v in cases.items() if v["equal"]])):
        summary[group]={r:compare([steps["models"][r+k] for k in keys]) for r in "IBC"} if keys else {}
        print(group,summary[group])
    pairs={}
    for a,b in (("I","C"), ("B","C"), ("I","B")):
        x,y=("IBC".index(r) for r in (a,b))
        t=[v["demonstrations"][x]-v["demonstrations"][y] for v in cases.values()]
        d=[v["edits"][x]-v["edits"][y] for v in cases.values()]
        pairs[a+b]=dict(first_faster=sum(u<0 for u in t),first_slower=sum(u>0 for u in t),
                        first_costlier=sum(u>0 for u in d),first_cheaper=sum(u<0 for u in d),
                        min_diff=min(t),max_diff=max(t))
    print("paired",pairs)
    with (root/"costs.json").open("x") as f:
        json.dump(dict(ok=True,cases=cases,groups=summary,pairs=pairs),f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    if sys.argv[1:]==["--domain"]:
        domain()
    else:
        native(Path(sys.argv[1]))
