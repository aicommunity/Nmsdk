"""One record per full family, never split variants between parts."""
from pathlib import Path
import gzip
import json
from multiprocessing import Pool
import sys
from design import routes, episodes
from net import sequential, potential


def dest(group,i):
    return Path("work",group,f"family{i:03}.json.gz")


def read(group,i):
    with gzip.open(dest(group,i)) as f:
        return json.load(f)


def compute(job):
    group,t=job
    potential.cache_clear()
    if group in ("dev","part01"):
        data=sequential(episodes(t))
    elif group in ("tune","part02"):
        from levels import progressive
        data=progressive(t)
    elif group=="part03":
        from generalize import transfer
        data=transfer(t)
    elif group=="part04":
        from stream import stream
        data=stream(t)
    else:
        raise ValueError(group)
    with gzip.open(dest(group,t["i"]),"xt",compresslevel=3) as f:
        json.dump(data,f,allow_nan=False)


def run(group,n):
    Path("work",group).mkdir()
    with Pool(int(n)) as pool:
        pool.map(compute,[(group,t) for t in routes(group)])
    print(group,len(routes(group)))


if __name__=="__main__":
    run(*sys.argv[1:])
