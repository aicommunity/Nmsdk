"""One source record is shared by all representations. No learner sees its metadata."""
from collections import Counter
import hashlib
from math import gcd
import json
from pathlib import Path
import random
import secrets
import sys

SIZES = dict(dev=8, tune=8, part01=160, part02=160, part03=160, part04=160)
CODES = ("raw", "fold", "pool", "address", "spacing", "number", "lag", "sham", "anchor")
PORTS = [12, 73, 105, 181, 232, 314, 336, 368]
BUFFER = 352


def generate(seed):
    root = Path("protocol/source")
    root.mkdir()
    (root/"seed.txt").write_text(str(seed)+"\n")
    rng = random.Random(seed)
    signatures = set()
    routes = [(p,q) for p in range(60,86) for q in range(62,101) if p!=q]
    rng.shuffle(routes)
    for group, n in SIZES.items():
        with (root/(group+".jsonl")).open("x") as f:
            for i in range(1,n+1):
                while True:
                    p,q = routes.pop()
                    key = (p//gcd(p,q),q//gcd(p,q))
                    if key not in signatures:
                        signatures.add(key)
                        break
                record = dict(i=i, p=p, q=q, ports=rng.sample(PORTS,4),
                              noise=[rng.choice((-4,-3,-2,-1,1,2,3,4)) for _ in range(6)],
                              rotation=rng.randrange(4))
                print(json.dumps(record,separators=(",",":")),file=f)
    print("different route ratios",len(signatures))
    for f in sorted(root.glob("*")):
        print(hashlib.sha256(f.read_bytes()).hexdigest(),f)


def routes(group):
    items = [json.loads(s) for s in Path("protocol/source",group+".jsonl").read_text().splitlines()]
    assert [t["i"] for t in items] == list(range(1,SIZES[group]+1))
    return items


def shape(t):
    p,q = t["p"],t["q"]
    return (0,p,p+q,2*p+q)


def motion(t, direction, onset, pace):
    # Four sites on a straight path with equal end gaps. pace/5 is the
    # transit time multiplier; a larger multiplier means lower speed.
    assert direction in (1,-1) and pace in (4,5,6)
    return list(zip(range(4)[::direction],(onset+(pace*d+2)//5 for d in shape(t)),strict=True))


def line_map(t, events, jitter=False):
    lines = {k:[] for k in sorted(t["ports"])}
    for j,(k,time) in enumerate(events):
        tick = time+(t["noise"][j] if jitter else 0)
        assert 0 < tick < 780
        lines[t["ports"][k]].append(tick)
    for ts in lines.values():
        assert all(b-a>20 for a,b in zip(ts,ts[1:]))
    return lines


def encode_motion(t, code, raw, jitter=False):
    """External codes explicitly compute direction from the observed end sites."""
    if code in ("raw","fold","pool"):
        n = dict(raw=4,fold=2,pool=1)[code]
        events = [(site%n,tick) for site,tick in raw]
    else:
        backward = int(raw[0][0]>raw[-1][0])
        base = raw[0][1]+BUFFER
        assert base >= raw[-1][1]
        times = list(shape(t))
        labels = [0]*4
        if code=="address":
            labels = [backward]*4
        elif code=="spacing":
            times[1] += 30*backward
            times[2] += 30*backward
        elif code=="number":
            if backward:
                times.pop(1)
        elif code in ("lag","anchor","sham"):
            for j in range(4):
                if j>0 or code!="anchor":
                    times[j] += 50*backward
            if code!="lag":
                labels[0] = 1
        else:
            raise ValueError(code)
        events = [(k,base+time) for k,time in zip(labels,times)]
    return line_map(t,events,jitter)


def view(lines, mode):
    events = sorted((tick,a) for a,ts in lines.items() for tick in ts)
    start,end = events[0][0], events[-1][0]
    if mode=="full":
        return tuple(events)
    if mode=="relative":
        return tuple((tick-start,a) for tick,a in events)
    if mode=="merged":
        return tuple(tick-start for tick,a in events)
    if mode=="order":
        return tuple(a for tick,a in events)
    if mode=="counts":
        return tuple(map(len,lines.values()))
    if mode=="first":
        return start
    if mode=="span":
        return end-start
    if mode=="number":
        return len(events)
    if mode=="frame":
        # Fixed schema, acquisition window and no class-dependent padding.
        return tuple(lines),1600
    raise ValueError(mode)


def bound(rows):
    # Best possible number of correct labels on the finite multiset.
    histogram = Counter(rows)
    return sum(max(histogram[x,1], histogram[x,-1]) for x in {x for x,y in rows})


def audit(t):
    result = {}
    for code in CODES:
        samples = []
        for pace in (4,5,6):
            for onset in (30,80):
                for direction in (1,-1):
                    raw = motion(t,direction,onset,pace)
                    lines = encode_motion(t,code,raw)
                    samples.append((lines,direction,onset,pace))
        scores = {mode:bound([(view(x,mode),y) for x,y,o,p in samples])
                  for mode in ("full","relative","merged","order","counts","first","span","number","frame")}
        scores["known_start"] = bound([(tuple((tick-o,a) for tick,a in view(x,"full")),y)
                                        for x,y,o,p in samples])
        scores["pace"] = bound([(view(x,"relative"),1 if p==4 else -1)
                                for x,y,o,p in samples if p!=5])
        scores["ports"] = len({a for x,y,o,p in samples for a in x if x[a]})
        scores["min_events"] = min(view(x,"number") for x,y,o,p in samples)
        scores["max_events"] = max(view(x,"number") for x,y,o,p in samples)
        scores["max_elapsed"] = max(view(x,"full")[-1][0]-o for x,y,o,p in samples)
        scores["exact_budget"] = int(scores["ports"]<=2 and scores["min_events"]==scores["max_events"]==4)
        scores["duration_budget"] = int(scores["max_elapsed"]<=400)
        result[code] = scores
    return result


def summarize(group):
    report = [audit(t) for t in routes(group)]
    for code in CODES:
        rows = [r[code] for r in report]
        if code==CODES[0]:
            print("code",*rows[0])
        print(code, *[sum(r[k] for r in rows) if k not in ("ports","min_events","max_events","max_elapsed")
                      else max(r[k] for r in rows) for k in rows[0]])
    with Path("work",group+".json").open("x") as f:
        json.dump(report,f,indent=1)


if __name__=="__main__":
    if sys.argv[1]=="generate":
        generate(int(sys.argv[2]) if len(sys.argv)>2 else secrets.randbits(256))
    else:
        summarize(sys.argv[1])
