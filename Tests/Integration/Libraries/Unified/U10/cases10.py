"""Distinct task families. The response is constant within each class."""
from pathlib import Path
import json
import random
import secrets
import sys
import hashlib
from design import routes
from motion import PORTS
from itertools import pairwise

ROOT=Path("protocol/cases")
SIZES={"dev":8,"tune":8,"part02":192,"part03":192,"part04":192}


def readcases(g):
    data=[json.loads(line) for line in (ROOT/(g+".jsonl")).read_text().splitlines()]
    assert [t["i"] for t in data]==list(range(1,SIZES[g]+1))
    return data


def tasks(seed):
    rng=random.Random(seed)
    old=set()
    for g in ("dev","tune","part01","part02","part03","part04"):
        for t in routes(g):
            gaps=tuple(y-x for x,y in pairwise(t["positions"]))
            old.update([gaps,gaps[::-1]])
    seen=set()
    with (ROOT/"seed.txt").open("x") as f:
        print(seed,file=f)
    for group,n in SIZES.items():
        with (ROOT/(group+".jsonl")).open("x") as f:
            for i in range(1,n+1):
                while True:
                    gaps=tuple(rng.randint(52,68) for j in range(3))
                    if gaps[0]!=gaps[-1] and gaps not in old:
                        old.update([gaps,gaps[::-1]])
                        break
                positions=[rng.randint(45,53)]
                for gap in gaps:
                    positions.append(positions[-1]+gap)
                while True:
                    span=rng.randint(315,475)
                    split=rng.randint(49,span//2-24)
                    if (span,split) not in seen:
                        seen.add((span,split))
                        break
                choice=(-3,-2,-1,1,2,3)
                rec=dict(i=i,positions=positions,end=positions[-1]+rng.randint(45,53),
                         noise=[rng.choice(choice) for j in range(6)],
                         order=rng.sample(range(4),4),ports=rng.sample(PORTS,2),
                         first=rng.randint(38,72),span=span,split=split,
                         short=rng.randint(24,184),onset=rng.randint(91,140))
                print(json.dumps(rec,separators=(",",":")),file=f)
    print("seed",seed,"tasks",len(seen))
    for p in sorted(ROOT.iterdir()):
        print(hashlib.sha256(p.read_bytes()).hexdigest(),p)


def shapes(t):
    a,s,h=t["first"],t["span"],t["split"]
    return dict(quiet=[[]],single=[[a]],near=[[a,a+t["short"]]],wide=[[a,a+s]],
                left=[[a,a+h,a+s]],right=[[a,a+s-h,a+s]],
                four=[[a+j*s//3 for j in range(4)]],
                six=[[a+j*s//5 for j in range(6)]])


def classes(t,multi=True):
    a,b=shapes(t)["left"][0],shapes(t)["right"][0]
    return [[x,[v+7 for v in y]] if multi else [x] for x,y in ((a,b),(b,a))]


if __name__=="__main__":
    tasks(int(sys.argv[1]) if len(sys.argv)>1 else secrets.randbits(256))
