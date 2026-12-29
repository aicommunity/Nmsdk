"""Prespecified close pulse pairs on D01 under direct, shared and replicated inputs."""
import json
from pathlib import Path
import numpy as np
from stem import active
from equations import TOL, predict, read_paths
from audit import read_traces, require, levels

root = Path("work/series06")
paths = read_paths(root/"D01/paths.tsv")
events = {f"{code}_x{x}": (x,0. if code=="D" else int(code[1:])/10) for code in ("D","I12","P12","I16","P16") for x in (43,44,46,47)}
data = read_traces(root/"pairs/pairs.tsv",events)
worst = 0.
for name,(x,gain) in events.items():
    raw = levels(name,(20,x,520,60,320,520))
    output = [active(line.tobytes(),gain) for line in raw]
    values = data[name]
    require(np.array_equal(values[:,:2],raw.T) and not values[:,5].any(),name)
    require(np.array_equal(values[:,2:4],np.stack([np.frombuffer(v,dtype=np.uint8) for v in output]).T),name)
    expected,_ = predict(paths, dict(zip((12,73),output)))
    worst = max(worst,float(np.max(np.abs(expected-values[:,4]))))
require(worst<TOL,"pair potential")
for code in ("12","16"):
    for x in (43,44,46,47):
        require(np.array_equal(data[f"I{code}_x{x}"],data[f"P{code}_x{x}"]),"replication changed pair transfer")
result = dict(max_abs_error=worst, trials=len(events), pairs=[])
for code,x in ((12,46),(16,43)):
    for g in ("D",f"I{code}",f"P{code}"):
        a,b = (data[f"{g}_x{t}"] for t in (x,x+1))
        rises,falls = [[np.flatnonzero(np.diff(d[:,2],prepend=0)==sign).tolist() for d in (a,b)]
                       for sign in (1,-1)]
        diff = float(np.max(np.abs(a[:,4]-b[:,4])))
        item = dict(scheme=g,x=[x,x+1],rises=rises,falls=falls,max_voltage_difference=diff,
                    levels_different=int((a[:,2]!=b[:,2]).sum()))
        result["pairs"].append(item)
        print(item)
with (root/"pairs.json").open("x") as f:
    json.dump(result,f,indent=2,allow_nan=False)
    f.write("\n")
