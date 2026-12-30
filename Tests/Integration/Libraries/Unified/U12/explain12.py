"""Descriptive decomposition after opening part02; no selection or training."""
from collections import Counter
import json
from design12 import readcases
from study10 import read
from results12 import interval


def describe():
    delta, matrix, errors, probes = Counter(), Counter(), Counter(), Counter()
    diffs = []
    example = None
    for t in readcases("part02"):
        c,v = [read("part02"+k,t["i"]) for k in "cv"]
        tally = 0
        for r in c["rows"]:
            if r["part"]!="standard":
                continue
            p,b = [r["responses"][m] for m in ("parallel","record")]
            if r["recognition"]["class_ok"]:
                start = next(u for line in r["starts"]["actual"] for u in line)
                shift = start-r["ends"][0]-22
                delta[shift]+=1
                assert [[k+shift for k in line] for line in p["ideal"]["got"]]==p["actual"]["got"]
                key = (b["actual"]["score"]["ok"], p["actual"]["score"]["ok"])
                matrix[key] += 1
                tally += key[1]-key[0]
                if key==(1,0) and example is None:
                    example = (t["i"],shift,r["want"],p["ideal"]["got"],p["actual"]["got"])
        diffs.append(tally/16)
        for r in v["rows"]:
            if r["part"] not in ("inside","outside"):
                continue
            for key,ans in r["answers"].items():
                modes=ans["modes"]
                probes[key]+=1
                errors["donor"+key]+=int(not modes["swapped"]["score"].get("donor",0))
                errors["retained"+key]+=int(modes["memory"]["got"]!=modes["actual"]["got"])
                errors["reset"+key]+=int(modes["reset"]["got"]!=[[],[]])
                errors["change"+key]+=int(modes["timed"]["got"]!=modes["actual"]["got"])
                errors["interval"+key]+=modes["actual"]["score"]["interval_error"]
    print("shift",sorted(delta.items()))
    print("record versus parallel",matrix)
    print("paired rate difference, CI",sum(diffs)/len(diffs),interval(diffs))
    print("example",json.dumps(example))
    print("checks",probes,errors)


if __name__=="__main__":
    describe()
