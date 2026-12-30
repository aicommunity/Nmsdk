"""Replication on the U09.04 records used to check the interface."""
from multiprocessing import Pool
from pathlib import Path
import json
import gzip
from stream import stream
from design import routes
from net import potential


def check(t):
    potential.cache_clear()
    with gzip.open(Path("../U09/work/part04",f"family{t['i']:03}.json.gz")) as f:
        saved=json.load(f)
    assert json.loads(json.dumps(stream(t),allow_nan=False))==saved
    return len(saved["stream"])


if __name__=="__main__":
    with Pool(10) as pool:
        results=pool.map(check,routes("part04"))
    print("U09.04 families, paired stimuli",len(results),sum(results))
