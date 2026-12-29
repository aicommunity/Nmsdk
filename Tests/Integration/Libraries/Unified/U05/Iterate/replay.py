"""Native replay of every D/new01 far error under each of D, I12 and I16."""
import json
from pathlib import Path
import numpy as np
from settings import configure
configure()
from audit import require, read_traces, levels
from grid import regions, centers, GAINS, SILENT
from stem import active


def main(work):
    root = work/"series06"
    grid = json.loads((root/"grid.json").read_text())
    _, masks = regions(centers("new01"))
    output = {}
    with np.load(root/"grid.npz",allow_pickle=False) as data:
        base = np.minimum.reduce([data[key][1] for key in grid["ids"]["D"]["new01"]])
        points = {f"x{i+41}y{j+81}": (int(i),int(j))
                  for i,j in zip(*np.nonzero(masks["far"] & (base < SILENT)))}
        require(len(points)==42,"coordinate count")
        for code in ("D","I12","I16"):
            trials = {name:{} for name in points}
            excluded = []
            for key in grid["ids"][code]["new01"]:
                path = work/"replay"/key
                log = (path/"stdout.log").read_text().splitlines()
                require(log[-1]=="REPLAY_PASS "+key,key)
                if not grid["models"][key]["admitted"][1]:
                    require("NOT_ADMITTED "+key in log and not (path/"replay.tsv").exists(), key)
                    excluded.append(key)
                    continue
                actual = read_traces(path/"replay.tsv",points)
                for name,(i,j) in points.items():
                    raw = levels(name,(20,i+41,520,60,j+81,520))
                    sent = np.stack([np.frombuffer(active(x.tobytes(),GAINS[code] or 0.),dtype=np.uint8)
                                     for x in raw])
                    a = actual[name]
                    require(np.array_equal(a[:,:2],raw.T) and np.array_equal(a[:,2:4],sent.T),
                            key+" input "+name)
                    spikes = np.flatnonzero(np.diff(a[:,5],prepend=0)>0).tolist()
                    require((spikes[0] if spikes else SILENT)==data[key][1,i,j], key+" tick "+name)
                    trials[name][key] = spikes
            row = dict(excluded=excluded, reactions=sum(any(t.values()) for t in trials.values()),
                       presentations=sum(len(t) for t in trials.values()),
                       per_neuron={k:sum(bool(t[k]) for t in trials.values())
                                   for k in next(iter(trials.values()))})
            print(code,row)
            output[code]=dict(row,trials=trials)
    with (work/"replay.json").open("x") as f:
        json.dump(output,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path("work"))
