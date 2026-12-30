"""Descriptive comparisons, one paired row per family, shape and input type."""
from collections import Counter
import json
from pathlib import Path
from families import examples
from removal import ROLES
from study import read


def summarize(group):
    totals = {}
    for i, tag, task in examples(group):
        for src, item in read(group, i, tag).items():
            c = totals.setdefault(src, Counter())
            c.update(dict(n=1, matched=int(item["matched"]),
                          growth=item["learning"]["attempts"]))
            for role in ROLES:
                r = item["roles"][role]
                full, cut = r["stay"], r["cut"]
                assert r["keep"]["global"] == (not cut["train_ok"])
                units = full["size"][3]-cut["size"][3]
                assert full["size"][2]-cut["size"][2] == 1 and units == item["op"][3]
                c.update({role+"_global":r["cost"],
                          role+"_no_spike":sum(e["spike"] < 0 for e in r["signals"].values())})
                for prefix in ("all", tag):
                    for mode, keep in r["keep"].items():
                        key = "-".join((src, role, prefix, mode))
                        row = totals.setdefault(key, Counter())
                        result = full if keep else cut
                        row.update(dict(n=1, removed=int(not keep), solved=int(result["ok"]),
                                        lost=int(full["ok"] and not result["ok"]),
                                        gained=int(not full["ok"] and result["ok"]),
                                        retained=int(result["retained"]),
                                        lost_old=int(full["retained"] and not result["retained"]),
                                        gained_old=int(not full["retained"] and result["retained"]),
                                        missed=result["misses"], false=result["false"],
                                        saved=units*int(not keep), trained=int(result["train_ok"]),
                                        unstable=int(bool(result["train"]["sensitive"] or
                                                          result["test"]["sensitive"]))))
    for key, row in totals.items():
        if "-" not in key:
            print(key, dict(row))
        elif "-all-" in key:
            if key.endswith("-stay"):
                print("method", *row)
            print(key, *row.values())
    (Path("work")/(group+".json")).write_text(json.dumps(totals, indent=2)+"\n")


if __name__ == "__main__":
    summarize("part04")
