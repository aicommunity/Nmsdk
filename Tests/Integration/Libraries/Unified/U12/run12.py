"""Rebuild both networks on identical inputs. Never supply a stored model."""
import hashlib
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path
from design12 import readcases
from study10 import save, read
import coupled
import combined
from independent12 import verify


def digest(obj):
    s = json.dumps(obj, sort_keys=True, separators=(",",":"), allow_nan=False)
    return hashlib.sha256(s.encode()).hexdigest()


def one(job):
    g,t = job
    begin = time.process_time()
    for suffix, evaluate in (("c",coupled.evaluate),("v",combined.evaluate)):
        save(g+suffix, t, evaluate(t))
    c,v = (read(g+k,t["i"]) for k in "cv")
    assert c["steps"] == v["steps"]
    stats = verify(t,c,v)
    save(g+"a",t,stats)
    for obj in (c,v):
        obj.pop("train_cpu")
    return dict(i=t["i"], constant=digest(c), variable=digest(v), audit=digest(stats),
                outputs=digest([c["rows"],v["rows"]]), cpu=time.process_time()-begin)


def main(group, jobs):
    tasks = readcases(group)
    for k in "cva":
        Path("work",group+k).mkdir()
    with Pool(int(jobs)) as pool:
        report = pool.map(one,[(group,t) for t in tasks])
    cpu = [r.pop("cpu") for r in report]
    with Path("work",group+".csv").open("x") as f:
        print("family,constant,variable,audit,outputs",file=f)
        for row in report:
            print(*row.values(), sep=",",file=f)
    print(group,len(tasks),"cpu",sum(cpu),"min",min(cpu),"max",max(cpu))
    print("digest",digest(report),"outputs",digest([r["outputs"] for r in report]))


if __name__ == "__main__":
    main(*sys.argv[1:])
