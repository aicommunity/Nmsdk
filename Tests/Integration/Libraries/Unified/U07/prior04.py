"""Descriptive check of initially unsolved tasks; no further changes to the learner."""
import json
from pathlib import Path
import sys
from study import read
from active import submit
from families import examples, trials
from replay04 import first_responses


def main(action, label):
    folder = Path("work", "native-"+label)
    if action=="prepare":
        folder.mkdir()
    count, audit = 0, {}
    for i, tag, task in examples("part04"):
        for src, item in read("part04", i, tag).items():
            states = item["roles"]["replacement"]
            if states["stay"]["ok"]:
                continue
            _, _, _, test = trials(task, src)
            seq = [(k, item["theta"], test[k][0]) for k in ("old", "new", "both")]
            for name in ("stay", "cut"):
                g = item["parent"] if name=="cut" else (item["parent"][0],item["op"])
                key = f"{i:03}-{tag}-{src}-{name}"
                n, waves = submit(action, folder, key, g, seq)
                count += n
                if waves:
                    ticks = first_responses(folder/key, seq)
                    assert all(t == states[name]["test"]["ticks"][k] for k,t in ticks.items())
                    audit[key] = ticks
    if action=="verify":
        (folder/"counts.json").write_text(json.dumps(dict(arrivals=count, ticks=audit))+"\n")


if __name__=="__main__":
    main(*sys.argv[1:])
