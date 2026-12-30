"""Count paired transitions, keeping rollback and forced interventions separate."""
from collections import Counter
import json
from samples import TAGS, GROUPS
from trial import OLD_TEST
from verify04 import read


def summary(data):
    totals = Counter()
    for r in data:
        c, x = r["chain"], r["active"]
        m = c["models"]
        totals["tasks"] += 1
        for key, v in m.items():
            errors = set(v["result"]["errors"])
            totals[key+"_admitted"] += v["bounds"]["theta"] > 0
            totals[key+"_full"] += int(not errors)
            totals[key+"_original"] += int(not OLD_TEST.intersection(errors))
            totals[key+"_first"] += int(not errors.difference({"next","joint","nextlate","nextnone"}))
            totals[key+"_sensitive"] += len(v["result"]["sensitive"])
            totals[key+"_relays"] += v["size"][-1]
        totals["probe01"] += len(c["trace"][1])
        totals["probe02"] += len(c["trace"][2])
        for key, take in c["ops"].items():
            totals[key+"_accepted"] += take
            totals["deletion_prices"] += c["train_size"][-1] if key != "clean" or take else 0
        if c["ops"]["clean"]:
            assert m["clean"] == m["two"]
            a = m["extra"]["result"]["errors"]
            b = m["clean"]["result"]["errors"]
            totals["saved"] += m["extra"]["size"][-1]-m["clean"]["size"][-1]
            totals["lost"] += int(not a and bool(b))
            totals["gained"] += int(bool(a) and not b)
        if not c["ops"]["loss01"] and not c["ops"]["loss02"]:
            assert m["two"] == m["undo01"] == m["undo02"]
            totals["restored"] += 1
        for name, result in x["models"].items():
            err = set(result["result"]["errors"])
            totals[name+"_full"] += int(not err)
            totals[name+"_old"] += int(not OLD_TEST.intersection(err))
            totals[name+"_failnew"] += int("new" in err)
            totals[name+"_sensitive"] += len(result["result"]["sensitive"])
            totals[name+"_relays"] += result["size"][-1]
        totals["cost_active"] += x["training"]
        for name, choice in x["decisions"].items():
            totals[name+"_removed"] += choice["delete"]
            totals[name+"_lost"] += int(not x["models"]["stay"]["result"]["errors"] and
                                         bool(x["models"][name]["result"]["errors"]))
    return totals


if __name__ == "__main__":
    parts = {tag: [read(i, tag) for i in range(1, GROUPS["part04"]+1)] for tag in TAGS}
    out = {k: summary(v) for k,v in parts.items()}
    out["all"] = summary([x for v in parts.values() for x in v])
    for k,v in out.items():
        print(k, *(v[m] for m in ("two_full", "extra_admitted", "extra_full", "clean_full", "restored",
                                  "plain_removed", "shift_removed", "plain_full", "shift_full")))
    print({k:v for k,v in out["all"].items() if v})
    with open("work/part04.json", "x") as f:
        json.dump(out, f, indent=1)
