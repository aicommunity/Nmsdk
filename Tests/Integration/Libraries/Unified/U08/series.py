"""Independent paired tasks. Each direction has its own neuron."""
from multiprocessing import Pool
import gzip
import json
from pathlib import Path
import sys
from motion import encode_motion, motion, routes
from presented import detect

MODES = ("unit","grown")
SIGNS = {"direct":1,"reverse":-1}
BASIC = ("raw","fold","pool","address","spacing","number")


def condition(t,code,y):
    def sample(direction,onset=30,pace=5,jitter=False):
        return encode_motion(t,code,motion(t,direction,onset,pace),jitter)
    teach = dict(target=(sample(y),True),other=(sample(-y),False),
                 quiet=({a:[] for a in sorted(t["ports"])},False))
    held = {}
    for rate,k in (("normal",5),("fast",4),("slow",6)):
        for perturb in (False,True):
            for d,tag in ((y,"yes"),(-y,"no")):
                name = rate+("noise" if perturb else "shift")+tag
                held[name] = sample(d,80,k,perturb),d==y
    return teach,held


def select(group):
    if group=="part03":
        from marker import cases
    elif group=="part04":
        from rotation import cases
    else:
        def cases(t,y):
            return {k:condition(t,k,y) for k in BASIC}
    return cases


def compute(job):
    group,t = job
    cases = select(group)
    results = {}
    for title,y in SIGNS.items():
        results[title] = {k:detect(train,test) for k,(train,test) in cases(t,y).items()}
    with gzip.open(file(group,t["i"]),"xt") as f:
        json.dump(results,f,allow_nan=False)


def file(group,i):
    return Path("work",group,f"route{i:03}.json.gz")


def read(group,i):
    with gzip.open(file(group,i)) as f:
        return json.load(f)


def run(group,n):
    Path("work",group).mkdir()
    with Pool(int(n)) as pool:
        pool.map(compute,[(group,t) for t in routes(group)])
    print(group,len(routes(group)))


if __name__=="__main__":
    run(*sys.argv[1:])
