"""Supplementary stationary transitions on the U05.07 center grid."""
from collections import Counter
import json
from pathlib import Path
import numpy as np
from settings import centers

HERE = Path("domain")


def require(ok, what):
    if not ok:
        raise ValueError(what)


def distance(x):
    return np.max(np.abs(x), axis=1)


def total(x):
    return np.abs(x).sum(axis=1)


def counts(x):
    return {str(k): int(n) for k,n in sorted(Counter(map(int,x)).items())}


def run(mode, base, start, c0, delta, end, c1, samples):
    n = len(base)
    links, clock = start.copy(), c0.copy()
    least, untouched = links.copy(), np.ones_like(links, dtype=bool)
    remaining = np.zeros(n, dtype=int)
    reset = np.maximum(c0,distance(base-start)) if mode == "R" else np.zeros(n,dtype=int)
    used, edits = np.full(n,2), np.zeros(n,dtype=int)
    commands = Counter()
    # Two stable probes have passed. Each row has an independent deadline.
    for t in range(3,41):
        active = remaining==0
        if not active.any():
            break
        restoring = active & (t <= 2+reset)
        learning = active & ~restoring
        err = delta+links-base-clock[:,None]
        d = np.maximum((1+err-links).max(axis=1), -clock)
        if mode=="C":
            d = d.clip(min=0)
        commands.update(counts_raw(d[learning]))
        aligned = learning & (d==0) & ~(err!=0).any(axis=1)
        used[active] = t
        remaining[aligned] = t
        require(not (t==40 and (remaining==0).any()), "unconfirmed before deadline")
        db = np.sign(d[:,None]-err)
        dc = np.sign(d)
        db[restoring] = np.sign((base-links)[restoring])
        dc[restoring] = -np.sign(clock[restoring])
        db[~active] = 0
        dc[~active] = 0
        links += db
        clock += dc
        untouched &= db==0
        least = np.minimum(least,links)
        edits += total(db)
        require(links.min()>=1 and links.max()<=641 and clock.min()>=0,"limits")
    forced = np.maximum(c0,c1) if mode=="C" else c1
    goal = end+(forced-c1)[:,None]
    origin = base if mode=="R" else start
    initial = np.zeros(n, dtype=int) if mode=="R" else c0
    bound = 3+reset+np.maximum(np.abs(forced-initial), distance(goal-origin))
    minimum = total(start-origin)+total(goal-origin)
    require(np.array_equal(links,goal) and np.array_equal(clock,forced),"endpoint "+mode)
    require(np.array_equal(used,bound) and np.array_equal(edits,minimum),"cost "+mode)
    require((least==np.minimum(np.minimum(start,origin),goal)).all(),"link history")
    for pos,data in samples.items():
        row = data[mode]
        require(row["final"]==links[pos].tolist() and row["offset"]==clock[pos] and
                row["retained_links"]==int(least[pos].sum()) and
                row["untouched_paths"]==int(untouched[pos].sum()) and
                (row["demonstrations"],row["edits"])==(used[pos],edits[pos]), "sample "+mode)
    stats = dict(cases=n, confirmed=int((remaining>0).sum()), canonical=int((clock==c1).sum()),
                 steps=int(used.sum()), edits=int(edits.sum()), max_steps=int(used.max()),
                 starting_links=int(start.sum()), retained_links=int(least.sum()),
                 untouched_paths=int(untouched.sum()), unmodified=int(untouched.all(axis=1).sum()),
                 commands=dict(sorted(commands.items())))
    return stats, used, edits


def counts_raw(v):
    u,c = np.unique(v, return_counts=True)
    return dict(zip(u.tolist(), c.tolist(), strict=True))


def main():
    report,arrays = {},{}
    reference = json.loads((HERE/"replay.json").read_text())
    require(reference["ok"] and not reference["active"],"integer controls")
    with np.load("../U05-07/domain/domain.npz") as scan, np.load("../U05-09/domain/domain.npz") as w:
        x,y,base = scan["x"],scan["y"],scan["initial"]
        require(len(x)==419*379 and len(np.unique((x-61)*379+y-101))==len(x)
                and x.min()==61 and x.max()==479 and y.min()==101 and y.max()==479
                and (x==w["x"]).all() and (y==w["y"]).all(), "grid")
        arrays.update(x=x,y=y)
        geometry = {}
        for gain in ("12","16"):
            delta = scan["shifts"+gain]
            clock = (1+delta-base).max(axis=1).clip(min=0)
            end = base+clock[:,None]-delta
            require((clock==scan["offset"+gain]).all() and
                    (total(end-base)==w["W"+gain+"edits"]).all() and
                    (1+np.maximum(clock,distance(end-base))==w["W"+gain+"steps"]).all(),"archive")
            geometry[gain] = delta,clock,end
        for to,src in (("12","16"),("16","12")):
            old,c0,start = geometry[src]
            delta,c1,end = geometry[to]
            samples = {}
            for i in range(1,29):
                a,b = centers(i)[i]
                idx, = np.flatnonzero((x==a)&(y==b))
                samples[idx] = reference["models"][f"T{to}{i:02d}"]["steady"]
            result = dict(shift_change=counts(c1-c0), equal_delays=int((old==delta).all(axis=1).sum()))
            for mode in "BRCP":
                init = (base,np.zeros_like(c0)) if mode=="B" else (start,c0)
                stats,time,cost = run(mode,base,*init,delta,end,c1,samples)
                result[mode] = stats
                arrays[mode+to+"steps"],arrays[mode+to+"edits"] = time,cost
            for field in ("steps","edits"):
                change = arrays["P"+to+field]-arrays["B"+to+field]
                result["P_minus_B_"+field] = dict(less=int((change<0).sum()), equal=int((change==0).sum()),
                    more=int((change>0).sum()), minimum=int(change.min()), maximum=int(change.max()))
            require((arrays["P"+to+"steps"] <= arrays["R"+to+"steps"]).all() and
                    (arrays["P"+to+"edits"] <= arrays["R"+to+"edits"]).all(),"triangle bound")
            print(to,result)
            report[to] = result
    with (HERE/"centers.npz").open("xb") as out:
        np.savez_compressed(out,**arrays)
    with np.load(HERE/"centers.npz") as saved:
        require(set(saved.files)==set(arrays) and all(np.array_equal(v,saved[k]) for k,v in arrays.items()),"saved")
    with (HERE/"centers.json").open("x") as out:
        json.dump(dict(ok=True,samples=56,directions=report),out,indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
