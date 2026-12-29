"""Audit U05.05 probe physics, measured selections, final time alignment and design."""
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import math
import sys
import numpy as np
from equations import Branch, TOL, TICKS, predict, read_paths
from audit import CYCLES, require

IDS = tuple(f'D{i:02d}' for i in range(1,17))


def verified_selection(steps, target):
    # Reconstruct the winner from measurements, independently of edit choices.
    unit = steps[0]["height"]
    seed = {10: 3, 20: 25}[target]
    candidates = []
    pos = 1
    for depth in (seed-1, seed, seed+1):
        choices = []
        for contacts in range(1, 4):
            step = steps[pos]
            require(step["path"][2:] == (depth, contacts, 1), "depth scan or contact order")
            choices.append((abs(step["height"]-unit), contacts, step["width"]))
            pos += 1
            if step["height"] >= unit:
                break
        _, count, w = min(choices)
        candidates.append((abs(w-1.4*target), depth, count, w))
    _, d, s, w = min(candidates)
    return (d, s), w, pos


def check(folder):
    ident = folder.name
    code = "V20"
    i = int(ident[-2:])-1
    a, b = CYCLES[i//4][i%4], CYCLES[i//4][(i+1)%4]
    lags = np.array([500, 520-a, 0, 460, 520-b, 0])
    state = [Branch(12 if j<3 else 73, int(t), 1, 1, 1) for j,t in enumerate(lags)]
    tuning = code[:1] in ("C", "V")
    visits = [[] for _ in state]
    error = 0.
    with (folder/"growth.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    n = len(rows)//6
    require(1<=n<=20 and n*6==len(rows), "step count")
    pulse = np.zeros(TICKS, dtype=np.uint8)
    pulse[20:40] = 1
    levels = {12: pulse.tobytes(), 73: pulse.tobytes()}
    changes = np.zeros((2,3), dtype=int)
    with (folder/"probes.tsv").open() as f:
        for step in range(n):
            data = [next(f).rstrip().split("\t") for _ in range(TICKS)]
            require(all(r[0]==f"step{step+1}_pulse" for r in data), "label")
            actual = np.asarray([r[1:] for r in data], dtype=float)
            require(actual.shape==(TICKS,11) and np.isfinite(actual).all() and
                    np.array_equal(actual[:,0],np.arange(TICKS)) and
                    np.array_equal(actual[:,1],pulse) and np.array_equal(actual[:,2],pulse)
                    and not actual[:,4].any(), "pulse or output")
            v, soma = predict(state, levels)
            err = max(float(np.max(abs(actual[:,3]-v))),float(np.max(abs(actual[:,5:].T-soma))))
            require(err<=TOL,f"{ident} probe {step+1}: error {err}")
            error = max(error, err)
            new = []
            for j, p in enumerate(state):
                r = rows[6*step+j]
                fields = tuple(int(r[k]) for k in ("address","lag","d","s","a"))
                require(int(r["step"])==step+1 and int(r["path"])==j+1 and fields==p, "history")
                y = actual[:,5+j]
                tick = int(y.argmax())
                height = float(y[tick])
                require(int(r["peak_tick"])==tick and float(r["peak"])==height and
                        0<tick<TICKS-1 and height>0, "observed peak")
                w = math.sqrt(height / (2*height-y[tick-1]-y[tick+1]))
                if tuning:
                    require(abs(float(r["width"])-w)<1e-10, "curvature")
                q = Branch(*fields[:2],*[int(r[k]) for k in ("new_d","new_s","new_a")])
                require(1<=q.length<=144 and 1<=q.contacts<=8 and 1<=q.delay<=641,"bounds")
                delta = np.subtract(q[2:],p[2:])
                for k,change in enumerate(delta.tolist()):
                    changes[int(change<0),k] += abs(change)
                visits[j].append(dict(path=p, height=height, tick=tick, width=w, after=q))
                new.append(q)
            state = new
        require(f.read()=="","extra training rows")
    require(state==read_paths(folder/"paths.tsv"),"persisted paths")
    text = (folder/"design.txt").read_text().split()
    require(text[:6]==["U05W1" if tuning else "U05V1","W" if tuning else code,"2","12","73","6"]
            and list(map(int,text[6:]))==[v for p in state for v in p],"persisted design")
    if i<8:
        for file in ("paths.tsv","design.txt"):
            require((folder/file).read_bytes()==(Path("../U05-04/work/series04")/f"V20{i+1 if i<4 else i+9:02d}"/file).read_bytes(),
                    "legacy geometry")
    if tuning:
        start = 1
        for j,path in enumerate(state):
            if code[0]=="V" and j not in (1,4):
                require(all(s["path"][2:4]==(1,1) for s in visits[j]),"fixed anchor")
                continue
            winner, width, pos = verified_selection(visits[j], int(code[1:]))
            require(all(v["path"][2:4]==winner for v in visits[j][pos:]) and
                    path[2:4]==winner and abs(visits[j][-1]["width"]-width)<1e-8, "selected depth")
            start = max(start,pos)
        require(n>start and all(all(s["path"].delay==1 for s in v[:start+1]) for v in visits),
                "premature delay change")
        for t in range(start,n):
            p = [v[t] for v in visits]
            r = [lag-s["tick"]+s["path"].delay for lag,s in zip(lags,p)]
            desired = np.array(r)-min(r)+1
            delays = np.array([s["path"].delay for s in p])
            proposal = delays+np.clip(desired-delays,-64,64)
            require(np.array_equal(proposal,[s["after"].delay for s in p]),"relay correction")
            require(np.array_equal(delays,desired)==(t==n-1),"alignment termination")
    final = [v[-1] for v in visits]
    require(all(any(s["path"]==p for s in v) for v,p in zip(visits,state)), "unmeasured choice")
    offsets = []
    for path in state:
        measured = next(s for s in visits[len(offsets)] if s["path"]==path)
        offsets.append(measured["tick"] - path.target_lag)
    require(max(offsets)==min(offsets), f"{ident} relative timing {offsets}")
    return dict(probes=n, max_error=error, peak_origin=offsets[0], additions=changes[0].tolist(),
                removals=changes[1].tolist(), paths=state, widths=[s["width"] for s in final],
                heights=[s["height"] for s in final])


def main(root):
    with ProcessPoolExecutor(max_workers=4) as pool:
        out = dict(zip(IDS,pool.map(check,[root/ident for ident in IDS]),strict=True))
    count = sum(m["probes"] for m in out.values())
    error = max(m["max_error"] for m in out.values())
    result = dict(models=out, probes=count, max_error=error)
    for code in ("D",):
        entries = [v for k,v in out.items() if k[:-2]==code]
        print(code, [m["probes"] for m in entries], [m["peak_origin"] for m in entries],
              [p[2:4] for p in entries[0]["paths"]], [round(w,5) for w in entries[0]["widths"]])
    print("probes", count, "max error",error)
    with (root/"growth.json").open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
