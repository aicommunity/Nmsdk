from collections import Counter
import json
from pathlib import Path
import sys
from design import routes
from run import read
from scores import paired


def read_all(group):
    return [read(group,t["i"]) for t in routes(group)]


def summarize(group):
    rows=read_all(group)
    totals={}
    flags={}
    effort=Counter()
    for r in rows:
        effort.update(r["expense"])
        for j,stage in enumerate(r["log"]):
            for name,d in stage.items():
                key=f"{j+1:02}-"+name
                c=totals.setdefault(key,Counter())
                flags.setdefault(key,[]).append(d["full"])
                for k in ("accepted","full","old","new","loss","gain","cost","cells","contacts","relays"):
                    c[k]+=int(d[k])
                for record in d["check"].values():
                    for k in ("miss","false","silent","conflict","outside"):
                        c[k]+=int(record[k])
    print("effort",dict(effort))
    print("method",*next(iter(totals.values())))
    for k,c in totals.items():
        print(k,*c.values())
    return dict(totals=totals,flags=flags,effort=effort)


def finish(group,record,pairs):
    flags=record["flags"]
    comparisons=[dict(names=[a,b],**paired(flags[a],flags[b])) for a,b in pairs]
    if group=="part04":
        previous=[json.loads(Path("work",g+".json").read_text()) for g in ("part01","part02","part03")]
        comparisons=[x for r in previous for x in r["pairs"]]+comparisons
        assert len(comparisons)==6
        high=0.
        for j,x in enumerate(sorted(comparisons,key=lambda p:p["p"])):
            high=max(high,min(1.,x["p"]*(6-j)))
            x["holm"]=high
    print(comparisons)
    with Path("work",group+".json").open("x") as f:
        json.dump(dict(record,pairs=comparisons),f,indent=1)


if __name__=="__main__":
    g=sys.argv[1]
    finish(g,summarize(g),[("04-bank","04-union"),("04-bank","04-fixed")])
