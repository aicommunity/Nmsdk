"""Predict stopping time and per-path cost from fixed delays, without replaying Observe.

Post hoc check. The formula requires a stationary additive delay and the
simultaneous unit update, including the shared clock step before local edits.
"""
from pathlib import Path
import json
import sys
from bisect import bisect_right


def check(value, label):
    if not value:
        raise ValueError(label)


def predict(lengths, shifts):
    capacity = [b-1 for b in lengths]
    q = [s-a for a, s in zip(capacity, shifts, strict=True)]
    clock = max(0, max(q))
    reached = [0]
    for k in range(1, clock+1):
        first = min(a for a, d in zip(capacity, q, strict=True) if d>=k)
        reached.append(1+max(reached[-1], first))
    changes = max(reached[-1], max(shifts)-clock)
    def c(t):
        return bisect_right(reached,t)-1
    def before(t):
        return [max(1,b-t,b-s+c(t)) for b,s in zip(lengths,shifts,strict=True)]
    removed = [min(a,max(t for t in range(s+1) if t+c(t)<=s))
               for a,s in zip(capacity,shifts,strict=True)]
    added = [m-s+clock for m,s in zip(removed,shifts,strict=True)]
    return dict(levels=reached, presentations=changes+1, deleted=removed, added=added,
                trajectory=[before(t) for t in range(changes+1)])


def main(root):
    steps = json.loads((root/"steps.json").read_text())
    check(steps["ok"],"step audit")
    rows = {}
    for key, row in steps["models"].items():
        if key[0] not in "IP":
            continue
        p = predict(row["direct"],row["shifts"])
        history = row["history"]
        check(p["trajectory"]==[s["before"] for s in history], key+" trajectory")
        check(p["levels"]==[0]+[s["step"] for s in history if s["next_offset"]>s["offset"]], key+" clock")
        check(p["presentations"]==len(history), key+" count")
        check(p["deleted"]==row["removed_by_path"] and p["added"]==row["added_by_path"], key+" cost")
        rows[key] = p
    check(len(rows)==48,"coverage")
    print("Predicted exactly",len(rows),"series and",sum(p["presentations"] for p in rows.values()),"steps.")
    with (root/"prediction.json").open("x") as f:
        json.dump(dict(ok=True,models=rows),f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
