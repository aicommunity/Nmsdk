"""A posteriori bounds under stationary, integer contact delays.

No fitted targets are supplied to the native iteration. Each endpoint and
initial error below comes from the independently reconstructed trajectories.
"""
import json
from pathlib import Path
import sys


def require(test, msg):
    if not test:
        raise ValueError(msg)


def analyze(name, model):
    d0 = model["direct"]
    delta = model["shifts"]
    clock = max(0, max(1 + t - d for t, d in zip(delta, d0, strict=True)))
    goal = [d-t+clock for d, t in zip(d0, delta, strict=True)]
    history = model["history"]
    require(min(delta) >= 0 and min(goal) >= 1 and max(goal) <= 641, name)
    require(history[0]["residual"] == delta and history[-1]["after"] == goal, name)
    require(history[-1]["offset"] == clock and not any(history[-1]["residual"]), name)
    for left, right in zip(history, history[1:]):
        c, c_next = left["offset"], right["offset"]
        require(0 <= c <= c_next <= clock and c_next-c <= 1, name)
        for u, v in zip(left["residual"], right["residual"], strict=True):
            require(0 <= v <= max(0, u-1), f"{name} non-contracting residual {u} -> {v}")
    # Unit changes of the shared clock and of each relay count are parallel.
    lower = 1 + max(clock, max(abs(t-clock) for t in delta))
    upper = 1 + max(delta)
    require(lower <= len(history) <= upper, name)
    return dict(presentations=len(history), lower=lower, upper=upper, clock=clock,
                tight_lower=int(lower==len(history)), tight_upper=int(upper==len(history)),
                slack=upper-len(history), peak=max(delta),
                edits=model["edits"], shortest=model["shortest_edits"],
                no_net_change=int(d0==goal), changed_back=int(d0==goal and model["edits"]>0))


def main(root):
    steps = json.loads((root/"steps.json").read_text())
    require(steps["ok"],"step audit")
    rows = {name: analyze(name, model) for name, model in steps["models"].items()
            if name.startswith(("I", "P"))}
    require(len(rows)==48,"coverage")
    groups = {}
    for code in ("I12","I16","P12","P16","I"):
        a = [v for k,v in rows.items() if k.startswith(code)]
        fields = ("presentations","lower","upper","tight_lower","tight_upper","edits",
                  "shortest","no_net_change","changed_back")
        result = {k:sum(r[k] for r in a) for k in fields}
        result.update(count=len(a),maximum=max(r["presentations"] for r in a),
                      minimum=min(r["presentations"] for r in a),largest_shift=max(r["peak"] for r in a))
        print(code, result)
        groups[code] = result
    with (root/"bounds.json").open("x") as f:
        json.dump(dict(ok=True, models=rows,groups=groups),f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
