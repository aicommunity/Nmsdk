"""An external direction encoder; matched four-event controls for the time mark."""
from collections import Counter
import json
from pathlib import Path
import sys
from motion import BUFFER, motion, routes, line_map, shape, encode_motion, view
from scores import summary
from series import SIGNS, read
from physical import measure, NO

CODES = ("lag","single","sham","anchor","moving","inside")


def sample(t,code,y,start=30,jitter=False,delta=0,remove=False):
    raw = motion(t,y,start,5)
    delay = 50*int(raw[0][0]>raw[-1][0])
    fixed = code in ("single","anchor","inside")
    index = 1 if code in ("moving","inside") else 0
    separate = code not in ("lag","single")
    labels = [0]*4
    labels[index] = int(separate)
    events = [(a,raw[0][1]+BUFFER+d+(0 if fixed and j==index else delay)
               +(delta if j==index else 0))
              for j,(a,d) in enumerate(zip(labels,shape(t),strict=True))]
    if remove:
        events.pop(index)
    data = line_map(t,events,jitter)
    if code in ("lag","sham","anchor") and not delta and not remove:
        assert data==encode_motion(t,code,raw,jitter)
    return data


def cases(t,y):
    output = {}
    for code in CODES:
        teach = dict(target=(sample(t,code,y),True),other=(sample(t,code,-y),False),
                     quiet=({a:[] for a in sorted(t["ports"])},False))
        held = {}
        for d,tag in ((y,"yes"),(-y,"no")):
            for label,jitter,delta in (("normalshift",False,0), ("normalnoise",True,0),
                                       ("early",False,-6), ("late",False,6)):
                held[label+tag] = sample(t,code,d,80,jitter,delta),d==y
        output[code] = teach,held
    return output


def diagnostic(group):
    details = {}
    totals = {}
    for t in routes(group):
        data = read(group,t["i"])
        family = {}
        for code in CODES:
            row = totals.setdefault(code,Counter())
            trials = {}
            for side,y in SIGNS.items():
                model = data[side][code]
                r = model["grown"]
                assert all(len(view(sample(t,code,d),"full"))==4 for d in (1,-1))
                if code in ("moving","inside"):
                    assert view(sample(t,code,1),"span")==view(sample(t,code,-1),"span")
                if not r["admit"]:
                    continue
                graph = model["history"][-1],NO
                test = {}
                for d,tag in ((y,"yes"),(-y,"no")):
                    test["deleted"+tag] = sample(t,code,d,80,remove=True),d==y
                    moved = dict(anchor="sham",inside="moving",single="lag").get(code,code)
                    test["moved"+tag] = sample(t,moved,d,80),d==y
                result = measure(graph,test,r["cal"]["theta"])
                trials[side] = result
                row["admitted"] += 1
                row["solved_before"] += int(r["ok"])
                for key in test:
                    row[key] += int(key in result["errors"])
                for prefix in ("deleted","moved"):
                    row[prefix+"_retained"] += int(r["ok"] and not any(
                        k.startswith(prefix) for k in result["errors"]))
            family[code] = trials
        details[t["i"]] = family
    for code,c in totals.items():
        print(code,dict(c))
    with Path("work",group+"-interventions.json").open("x") as f:
        json.dump(dict(totals=totals,details=details),f)


if __name__=="__main__":
    summary(sys.argv[1],["normal","early","late"],[("anchor-grown","sham-grown"),
                                                   ("anchor-grown","single-grown")])
    diagnostic(sys.argv[1])
