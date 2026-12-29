"""Confirm every distant direct response in new01 by native post-map replay."""
from pathlib import Path
import numpy as np
import json
from audit import require, read_traces, levels
from grid import regions, centers, SILENT


def main(root):
    path = root/"series05"
    maps = path/"grid.npz"
    if not maps.exists():
        maps = path/"grid-D.npz"
    _,masks = regions(centers("new01"))
    with np.load(maps,allow_pickle=False) as data:
        keys = ["D09","D10","D11","D12"]
        union = np.minimum.reduce([data[key][1] for key in keys])
        points = np.argwhere(masks["far"] & (union<SILENT))
        require(len(points)==17,"number of errors to replay")
        rows = {f"x{i+41}y{j+81}": (int(i),int(j)) for i,j in points}
        report = {name:dict(x=i+41,y=j+81,first=int(union[i,j]),native={})
                  for name,(i,j) in rows.items()}
        for key in keys:
            trace = read_traces(root/"replay"/(key+".tsv"),rows)
            for name,(i,j) in rows.items():
                ref = levels(name,(20,i+41,520,60,j+81,520))
                require(np.array_equal(trace[name][:,:2],ref.T) and
                        np.array_equal(trace[name][:,2:4],ref.T),"replay inputs")
                fronts = np.flatnonzero(np.diff(trace[name][:,5],prepend=0)>0).tolist()
                first = fronts[0] if fronts else SILENT
                require(first==data[key][1,i,j]==data[key][0,i,j],"replay mismatch")
                report[name]["native"][key]=fronts
    print(len(report),"native matches",[(key,sum(len(v["native"][key]) for v in report.values()))
                                        for key in keys])
    print("ticks",sorted({item["first"] for item in report.values()}))
    with (root/"replay.json").open("x") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path("work"))
