"""On the 17 direct-control errors, check all five quartets under their own K2."""
import numpy as np
import json
from pathlib import Path
from audit import require, read_traces, levels, GAINS
from stem import active


def main(root):
    points = json.loads((root/"replay.json").read_text())
    require(len(points)==17,"match coverage")
    models = json.loads((root/"series05/grid.json").read_text())["models"]
    result = {}
    with np.load(root/"series05/grid.npz",allow_pickle=False) as data:
        for code,gain in GAINS.items():
            items = {name:{} for name in points}
            excluded = []
            for suffix in ("09","10","11","12"):
                key=code+suffix
                if not models[key]["admitted"][1]:
                    require(not (root/"matched"/code/(key+".tsv")).exists() and
                            np.all(data[key][1]==1600),"excluded model")
                    excluded.append(key)
                    continue
                trace = read_traces(root/"matched"/code/(key+".tsv"),points)
                for name,row in points.items():
                    x,y = row["x"],row["y"]
                    ref = levels(name,(20,x,520,60,y,520))
                    sent = np.stack([np.frombuffer(active(v.tobytes(),gain or 0.),dtype=np.uint8) for v in ref])
                    require(np.array_equal(trace[name][:,:2],ref.T) and
                            np.array_equal(trace[name][:,2:4],sent.T),"matching inputs")
                    fronts = np.flatnonzero(np.diff(trace[name][:,5],prepend=0)>0).tolist()
                    first = fronts[0] if fronts else 1600
                    require(first==data[key][1,x-41,y-81],"replay mismatch")
                    items[name][key]=fronts
            result[code]=dict(hits=sum(any(a.values()) for a in items.values()),individual=items,excluded=excluded)
            print(code,result[code]["hits"],"/",len(items),"excluded",excluded)
    with (root/"matched.json").open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path("work"))
