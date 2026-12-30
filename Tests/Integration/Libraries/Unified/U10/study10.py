"""Sequentially opened tasks. One gzip file for each independent family."""
from collections import Counter
import gzip
import json
from multiprocessing import Pool
from pathlib import Path
import sys
import time
from cases10 import readcases,shapes
from matching import score
from output import learn,launch,shifted
from scores import paired

METHODS=("mono","parallel","direct","analytic","fixed","record")


def file(group,i):
    return Path("work",group,f"family{i:03}.json.gz")


def read(group,i):
    with gzip.open(file(group,i)) as f:
        return json.load(f)


def save(group,t,data):
    with gzip.open(file(group,t["i"]),"xt",compresslevel=3) as f:
        json.dump(data,f,allow_nan=False)


def assess(d,want,starts,audit=None):
    got=launch(d["net"],starts,audit)
    assert got is not None
    return dict(want=want,got=got,starts=starts,**score(want,got))


def work(job):
    group,t=job
    data={}
    for shape,target in shapes(t).items():
        states={}
        for m in METHODS:
            start=time.process_time()
            d=states[m]=learn([target],m)
            d["cpu"]=time.process_time()-start
        for d in states.values():
            d["tests"]=[assess(d,shifted(target,k),[[k]]) for k in (t["onset"],195)]
            d["full"]=d["accepted"] and all(z["ok"] for z in d["tests"])
        data[shape]=states
    save(group,t,data)


def run(group,jobs,worker=work):
    cases=readcases(group)
    Path("work",group).mkdir()
    with Pool(int(jobs)) as pool:
        pool.map(worker,[(group,t) for t in cases])
    print(group,len(cases))


def finish(g,summary,tests):
    flags=summary["flags"]
    comparisons=[dict(names=[a,b],**paired(flags[a],flags[b])) for a,b in tests]
    if g=="part04":
        prev=[json.loads(Path("work",k+".json").read_text()) for k in ("part02","part03")]
        comparisons=[v for p in prev for v in p["pairs"]]+comparisons
        assert len(comparisons)==6
        high=0.
        for j,r in enumerate(sorted(comparisons,key=lambda x:x["p"])):
            high=max(high,min(1.,(6-j)*r["p"]))
            r["holm"]=high
    print(comparisons)
    with Path("work",g+".json").open("x") as f:
        json.dump(dict(summary,pairs=comparisons),f,indent=1)


def add(c,d):
    for k in ("accepted","cells","paths","relays","stored","probes","cpu"):
        c[k]+=d[k]
    c["tasks"]+=1
    c["full"]+=int(d["full"])
    for z in d["tests"]:
        c["trials"]+=1
        for k in ("ok","exact","miss","extra","wrong_line","early","tail","first_error",
                  "interval_error","intervals","matched","timing"):
            c[k]+=z[k]
        if d["accepted"]:
            c["approved"]+=1
            c["approved_ok"]+=z["ok"]


def summarize(g):
    totals,flags={},{}
    for t in readcases(g):
        for name,models in read(g,t["i"]).items():
            for m,d in models.items():
                k=name+"-"+m
                add(totals.setdefault(k,Counter()),d)
                flags.setdefault(k,[]).append(d["full"])
    for name in shapes(readcases(g)[0]):
        print(name,*[(m,totals[name+"-"+m]["full"],totals[name+"-"+m]["accepted"]) for m in METHODS])
    finish(g,dict(totals=totals,flags=flags),[("near-parallel","near-mono"),
        ("wide-parallel","wide-mono"),("six-parallel","six-fixed")])


if __name__=="__main__":
    run(*sys.argv[1:])
    summarize(sys.argv[1])
