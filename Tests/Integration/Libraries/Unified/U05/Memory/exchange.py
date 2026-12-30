"""Secondary description of the exchange in the paired native records."""
import json
from collections import Counter
from pathlib import Path
import sys


def require(condition, description):
    if not condition:
        raise ValueError(description)


def compare(models, keys):
    qcodes, wcodes, h = Counter(), Counter(), Counter()
    choices = corrections = forced = confirmations = different = 0
    changes = []
    for key in keys:
        q, w = models["Q"+key], models["W"+key]
        require(w["direct"] == q["direct"] and min(w["direct"]) == 1, key)
        h[w["offset"]] += 1
        varied = []
        for a,b in zip(q["history"], w["history"], strict=True):
            require(a["done"] == b["done"] and a["offset"] == b["offset"], key)
            if a["after"] != b["after"]:
                varied.append(a["step"])
            qcodes[a["signal"]] += 1
            wcodes[b["signal"]] += 1
            lo,hi = b["memory_before"]
            if lo and hi < 2*lo:
                require(b["signal"] == 0, "deducible zero")
                forced += 1
            elif lo:
                choices += 1
            elif b["done"]:
                confirmations += 1
            else:
                corrections += 1
        if varied:
            changes.append(dict(pair=key, steps=varied))
            different += len(varied)
    n = sum(qcodes.values())
    require(len(keys) == confirmations and set(wcodes) <= {0,1} and
            n == sum(wcodes.values()) == choices+forced+corrections+confirmations, "coverage")
    return dict(pairs=len(keys), presentations=n, offsets=dict(h), q=dict(qcodes), w=dict(wcodes),
                split_possible=choices, forced_zero=forced, corrections=corrections,
                confirmations=confirmations, different_pairs=len(changes),
                different_steps=different, changes=changes)


def main(root):
    data = json.loads((root/"steps.json").read_text())
    require(data["ok"], "step verification")
    groups = {}
    for label,lo,hi in (("prior",1,12),("u08",13,20),("new",21,28),("all",1,28)):
        keys = [f"{g}{i:02d}" for g in (12,16) for i in range(lo,hi+1)]
        groups[label] = compare(data["models"], keys)
        print(label, {k:v for k,v in groups[label].items() if k != "changes"})
    with (root/"exchange.json").open("x") as out:
        json.dump(dict(ok=True, groups=groups), out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
