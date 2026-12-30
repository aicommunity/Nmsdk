"""Run from U08 beside the unmodified U07 server directory."""
import gzip
import json
from pathlib import Path
from multiprocessing import Pool
from families import examples
from joint import joint


def compare(job):
    i, tag, task = job
    result = {src:joint(task, src) for src in ("blank", "busy")}
    with gzip.open(Path("../U07/work/part03", f"{i:03}-{tag}.json.gz")) as f:
        baseline = json.load(f)
    assert baseline == json.loads(json.dumps(result, allow_nan=False))
    return [int(r["records"][mode]["ok"]) for r in result.values() for mode in ("marked","clock")]


if __name__ == "__main__":
    with Pool(10) as pool:
        rows = list(pool.imap(compare, examples("part03")))
    print("U07.03 exact records, marked/clock blank then busy", len(rows), *map(sum,zip(*rows)))
