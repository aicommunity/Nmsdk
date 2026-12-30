"""A direction is the relation between positions encoded on two lines."""
from collections import Counter
import json
from pathlib import Path
import sys
from motion import shape, line_map, routes, view, bound
from physical import predict, NO
from series import MODES, read, SIGNS
from scores import paired,good

CODES = ("joint","sorted","first","second")


def pair(edge,direction):
    # A directed edge on the ring 0--1--2--3--0. Only the source uses y.
    a,b = edge, (edge+1)%4
    return (a,b) if direction==1 else (b,a)


def encode(t,code,positions,onset,jitter):
    delay = [55+d for d in shape(t)]
    end = delay[-1]+55
    # The same position has the same perturbation in both directions.
    noise = t["noise"] if jitter else [0]*6
    a,b = positions
    if code=="sorted":
        a,b = sorted((a,b))
    elif code=="first":
        b = a
    elif code=="second":
        a = b
    else:
        assert code=="joint"
    events = []
    for line,j in enumerate((a,b)):
        events.extend(((line,onset+noise[0]),(line,onset+delay[j]+noise[j+1]),
                       (line,onset+end+noise[5])))
    return line_map(t,events)


def cases(t,y):
    output = {}
    learned = t["rotation"]
    for code in CODES:
        target = encode(t,code,pair(learned,y),30,False)
        other = encode(t,code,pair(learned,-y),30,False)
        teach = dict(target=(target,True),other=(other,False),quiet=({a:[] for a in target},False))
        held = {}
        for step in range(4):
            edge = (learned+step)%4
            prefix = "known" if step==0 else f"novel{step:02}"
            for jitter in (False,True):
                for d,label in ((y,"yes"),(-y,"no")):
                    name = prefix+("noise" if jitter else "shift")+label
                    held[name] = encode(t,code,pair(edge,d),80,jitter), d==y
        assert len(held)==16
        output[code] = teach,held
    return output


def audit(t):
    # A hand-written decoder is given the codebook but never the direction.
    a,b = t["ports"][:2]
    reference = shape(t)
    record = {}
    for code in CODES:
        scores = Counter()
        for noise in (False,True):
            rows = [(encode(t,code,pair(edge,y),80,noise),y) for edge in range(4) for y in (1,-1)]
            for projection in ("A","B","merged","all"):
                def signature(x):
                    if projection in ("A","B"):
                        return tuple(x[a if projection=="A" else b])
                    if projection=="merged":
                        return tuple(sorted(tick for stream in x.values() for tick in stream))
                    return view(x,"full")
                correct = bound([(signature(x),y) for x,y in rows])
                if code=="joint":
                    assert correct == (8 if projection=="all" else 4)
                elif projection=="all":
                    assert correct==4
                scores[projection]+=correct
            if code=="joint":
                for x,y in rows:
                    position = []
                    for addr in (a,b):
                        start,middle,end = x[addr]
                        position.append(min(range(4),key=lambda j:abs(middle-start-55-reference[j])))
                    delta = (position[1]-position[0])%4
                    assert delta in (1,3)
                    scores["decoder"] += int((1 if delta==1 else -1)==y)
        record[code] = scores
    return record


def interval(paths,test):
    # Diagnostic only, computed AFTER the primary outcomes are frozen.
    # A positive must not fire before the response window. Later activity
    # after its first accepted response is immaterial.
    lo,hi = 0.,1.
    for lines,pos in test.values():
        v = predict((paths,NO),lines)
        if pos:
            last = max(tick for stream in lines.values() for tick in stream)
            lo = max(lo,float(v[:last].max()))
            hi = min(hi,float(v[last:last+501].max()))
        else:
            lo = max(lo,float(v.max()))
    return dict(lo=lo,hi=hi,feasible=lo<.5*(lo+hi)<hi)


def analyze(group):
    totals,flags,diagnostics,controls = {},{},[],{}
    for t in routes(group):
        data = read(group,t["i"])
        checks = audit(t)
        tests = {side:cases(t,y) for side,y in SIGNS.items()}
        candidate = {}
        for code in CODES:
            controls.setdefault(code,Counter()).update(checks[code])
            for mode in MODES:
                name = code+"-"+mode
                pair_records = [z[code][mode] for z in data.values()]
                known = all(good(r,"known") for r in pair_records)
                novel = all(good(r,"novel") for r in pair_records)
                both = all(r["ok"] for r in pair_records)
                assert both == (known and novel)
                flags.setdefault(name,[]).append(known)
                row = totals.setdefault(name,Counter())
                row.update(dict(admit_pair=int(all(r["admit"] for r in pair_records)),
                                known=int(known),novel=int(novel),all=int(both)))
                for side in SIGNS:
                    exp = data[side][code]
                    r = exp[mode]
                    errors = r.get("check",{}).get("errors",[])
                    row.update(dict(admit=int(r["admit"]),known_det=int(good(r,"known")),
                                    all_det=int(r["ok"]),missed=r.get("misses",0),false=r.get("false",0),
                                    missed_known=sum(k.startswith("known") and k.endswith("yes") for k in errors),
                                    false_known=sum(k.startswith("known") and k.endswith("no") for k in errors),
                                    unstable=sum(len(r.get(q,{}).get("sensitive",[])) for q in ("fit","check")),
                                    probes=exp["probes"] if mode=="grown" else 0,
                                    changes=exp["changes"] if mode=="grown" else 0,
                                    links=r["size"][3],contacts=r["size"][2]))
                    if code=="joint":
                        test = tests[side][code][1]
                        paths = exp["history"][0 if mode=="unit" else -1]
                        simple = {k:v for k,v in test.items() if "shift" in k}
                        check = dict(clean=interval(paths,simple),all=interval(paths,test))
                        candidate[name+"-"+side] = check
                        row["possible_clean"] += int(check["clean"]["feasible"])
                        row["possible_all"] += int(check["all"]["feasible"])
        diagnostics.append(candidate)
    for code,c in controls.items():
        print(code,dict(c))
    for k,c in totals.items():
        if k=="joint-unit":
            print("condition",*c)
        print(k,*c.values())
    pairs = []
    for stage in ("part02","part03"):
        pairs.extend(json.loads(Path("work",stage+".json").read_text())["pairs"])
    pairs.append(dict(names=["joint-grown-known","sorted-grown-known"],
                      **paired(flags["joint-grown"],flags["sorted-grown"])))
    assert len(pairs)==6
    maximum = 0.
    for i,r in enumerate(sorted(pairs,key=lambda x:x["p"])):
        maximum=max(maximum,min(1.,(len(pairs)-i)*r["p"]))
        r["holm"]=maximum
    print(pairs)
    with Path("work",group+".json").open("x") as f:
        json.dump(dict(totals=totals,pairs=pairs,controls=controls,
                       known=flags,diagnostics=diagnostics),f,indent=1)


if __name__=="__main__":
    analyze(sys.argv[1])
