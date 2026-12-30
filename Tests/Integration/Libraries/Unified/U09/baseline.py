"""Reproduce the original U08.04 training, including the saved numerical controls."""
from multiprocessing import Pool
from pathlib import Path
import gzip
import json
from motion import routes
from series import SIGNS
from rotation import cases
from presented import detect


def repeat(t):
    with gzip.open(Path("../U08/work/part04",f"route{t['i']:03}.json.gz")) as f:
        archived = json.load(f)
    now = {side:{k:detect(a,b) for k,(a,b) in cases(t,y).items()} for side,y in SIGNS.items()}
    assert json.loads(json.dumps(now,allow_nan=False))==archived
    return sum(len(d) for d in now.values())


if __name__=="__main__":
    with Pool(10) as pool:
        rows=pool.map(repeat,routes("part04"))
    print("U08.04 matching families and detectors",len(rows),sum(rows))
