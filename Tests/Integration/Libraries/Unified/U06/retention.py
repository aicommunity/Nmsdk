"""Paired effects on the previously learned input. No test threshold is fitted."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from samples import examples, demonstration, trials
from physical import predict, policy
from trial import load


def audit(group):
    keys = {"part02": "DSB", "part03": "SX"}[group]
    summary = {k: Counter() for k in keys}
    for i, tag, times in examples(group):
        old = demonstration(tag, times)
        base, _, _ = trials(old, 401 if group == "part02" else 12)
        data = load(group, i, tag)
        original = data["normal"]["original"]
        p = predict(original, base["old"][0])
        for k in keys:
            r = data["normal"]["records"][k]
            v = data["veto"]["records"][k]
            graph = r["graph"]
            assert graph == v["graph"]
            y = predict(graph, base["old"][0])
            c = summary[k]
            if group == "part02":
                factor = len(old)/(len(old)+1) if k == "D" else 1.
                delta = float(np.max(np.abs(factor*p-y)))
                c["max_change"] = max(c["max_change"], delta)
                if k in "SD":
                    assert delta < 1e-10
            else:
                second = data["normal"]["records"]["X"]
                assert np.array_equal(y, predict(second["graph"], base["old"][0]))
            peaks = v["cal"]["peaks"]
            c["coactive_larger"] += peaks["both"][1] > peaks["old"][0]+2e-10
            c["lost_previous"] += "old" in r["previous"]["errors"]
            c["retained_tests"] += int(r["retained"])
            # Physical removal of the only added terminal restores the
            # original topology. Reuse its measured joint teaching bounds.
            removed = data["normal"]["records"]["N"]["cal"]
            c["deletions_accepted"] += policy.prune(removed["lo"], removed["hi"], 1,
                                                      int(k in "DB"), int(r["size"][3]-sum(p[4] for p in original[0])))
    print(json.dumps(summary))
    with open(Path("work")/(group+"-retention.json"), "x") as f:
        json.dump(summary, f, indent=1)


if __name__ == "__main__":
    audit(sys.argv[1])
