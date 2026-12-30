"""Reproduce the complete paired U10.04 outputs before studying variable responses."""
from multiprocessing import Pool
from pathlib import Path
import gzip
import json
from coupled import evaluate,readcases


def check(t):
    with gzip.open(Path("../U10/work/part04",f"family{t['i']:03}.json.gz")) as f:
        baseline=json.load(f)
    actual=json.loads(json.dumps(evaluate(t),allow_nan=False))
    for record in (baseline,actual):
        record.pop("train_cpu")
    assert baseline==actual
    return sum(r["part"]=="standard" for r in actual["rows"])


if __name__=="__main__":
    with Pool(10) as pool:
        result=pool.map(check,readcases("part04"))
    print("U10.04 families, primary records",len(result),sum(result))
