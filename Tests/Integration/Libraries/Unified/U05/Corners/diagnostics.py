"""Descriptive analysis after U05.04. Read the sealed maps without changing any decision."""
import json
from pathlib import Path
import sys
import numpy as np


def describe(root):
    grid, margin = (json.loads((root/(stem+".json")).read_text()) for stem in ("grid","margin"))
    names = tuple(grid["groups"])
    if names != ("old","fresh","new01","new02","new03","new04"):
        raise ValueError("unexpected panel order")
    x, y = np.arange(41,500)[:,None], np.arange(81,500)[None,:]
    with np.load(root/"grid.npz",allow_pickle=False) as data:
        for label, panels in (("replication",names[:2]),("new",names[2:])):
            totals = np.zeros(8,dtype=np.int64)
            for panel in panels:
                ids = grid["ids"][panel]
                if not all(all(grid["models"][key]["admitted"]) for key in ids):
                    raise ValueError("cannot pool rejected models")
                d = np.minimum.reduce([np.maximum(abs(x-a),abs(y-b)) for a,b in grid["centers"][panel]])
                gap = (d>20)&(d<60)
                hit = np.minimum.reduce([data[key] for key in ids])[:,gap] < grid["silent"]
                row = [int((d<=20).sum()), int((d>=60).sum()), int(gap.sum()),
                       *hit.sum(axis=1).tolist(),int((~hit[0]&hit[1]).sum()),int((hit[0]&~hit[1]).sum())]
                if not all(rule["ignored"]==row[2] for rule in grid["groups"][panel]):
                    raise ValueError("free band size")
                print(panel,*row)
                totals += np.asarray(row)
            print(label,dict(zip(("positive","far","intermediate","K1","K2","K3","gained","lost"),
                                 totals.tolist())))
            keys = [key for p in panels for key in grid["ids"][p]]
            for k, rule in enumerate(grid["rules"]):
                print(label,rule,{col:min((margin["models"][key]["margins"][k][col],key) for key in keys)
                                  for col in ("own","own_remaining","far","early")})
    shifts = {}
    for key,model in margin["models"].items():
        a,b = model["center"]
        for u,w,t in model["weakest"]["points"]:
            shifts.setdefault((u-a,w-b),[]).append((key,t))
    print("minimum shifts",shifts)


if __name__=="__main__":
    describe(Path(sys.argv[1]))
