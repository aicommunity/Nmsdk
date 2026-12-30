"""Sample independent task families once, before the pilot, never by outcome."""
from itertools import product, pairwise
from pathlib import Path
import hashlib
import json
import random
import secrets
import sys

ROOT = Path("protocol/data")
SIZE = dict(dev=12, tune=12, part02=288, part03=288)
PORTS = (12, 73, 105, 181, 232, 314, 336, 368)


def rows(p):
    return [json.loads(s) for s in p.read_text().splitlines()]


def readcases(g):
    data = rows(ROOT/(g+".jsonl"))
    assert [t["i"] for t in data] == list(range(1, SIZE[g]+1))
    return data


def signature(t):
    gaps = tuple(b-a for a,b in pairwise(t["positions"]))
    return min(gaps, gaps[::-1])


def generate(seed):
    rng = random.Random(seed)
    used, shapes, laws = set(), set(), set()
    for folder in ("routes", "cases", "prior11"):
        for path in sorted(Path("protocol", folder).glob("*.jsonl")):
            for t in rows(path):
                used.add(signature(t))
                if "span" in t:
                    shapes.add((t["span"], t["split"]))
                if "bias" in t:
                    laws.add((t["first"], t["bias"]))
    free = [g for g in product(range(52,69), repeat=3) if g[0]<g[-1] and g not in used]
    rules = [q for q in product(range(39,71),range(24,61)) if q not in laws]
    assert min(len(free),len(rules)) >= sum(SIZE.values())
    print("available", len(free), len(rules))
    rng.shuffle(free)
    rng.shuffle(rules)
    with (ROOT/"seed.txt").open("x") as f:
        print(seed, file=f)
    reserved = shapes.copy()
    for group,n in SIZE.items():
        path = ROOT/(group+".jsonl")
        with path.open("x") as f:
            for i in range(1,n+1):
                g = free.pop()
                positions = [rng.randint(45,53)]
                for gap in (g if rng.randrange(2) else g[::-1]):
                    positions.append(positions[-1]+gap)
                first,bias = rules.pop()
                while True:
                    span = rng.randint(315,475)
                    split = rng.randint(49,span//2-24)
                    if (span,split) not in reserved:
                        reserved.add((span,split))
                        break
                t = dict(i=i, positions=positions, end=positions[-1]+rng.randint(45,53),
                         noise=[rng.choice((-3,-2,-1,1,2,3)) for _ in range(6)],
                         order=rng.sample(range(4),4), ports=rng.sample(PORTS,2),
                         first=first, span=span, split=split, short=rng.randint(24,184),
                         onset=rng.randint(91,115), bias=bias, offset=rng.randint(30,45))
                print(json.dumps(t,separators=(",",":")),file=f)
        for t in readcases(group):
            s = signature(t)
            c = t["span"],t["split"]
            v = t["first"],t["bias"]
            assert s not in used and c not in shapes and v not in laws
            used.add(s)
            shapes.add(c)
            laws.add(v)
        print(group, n, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    generate(int(sys.argv[1]) if len(sys.argv)>1 else secrets.randbits(256))
