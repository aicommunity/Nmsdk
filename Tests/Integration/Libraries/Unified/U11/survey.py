"""Full grid of sensor separation and translation controls."""
from collections import Counter
import json
from pathlib import Path
import sys
from inspect10 import Audit
from markers import SLOTS,LO,HI,LOW,HIGH,THETA,packet,output,held,delivered,detector,stimulus


def stimuli():
    for a in (63,105,147):
        for d in range(LO-1,HI+2):
            yield a,a+d,d if d in SLOTS else None
    for a,b in ((-1,-1),(105,-1),(-1,195),(195,105),(105,105)):
        yield a,b,None


def survey():
    data=[]
    c=Counter()
    for a,b,d in stimuli():
        p=packet(a,b)
        events=delivered(p,400)
        register=held(a,b,400)
        target=d-LO if d is not None else -1
        c["valid" if d else "invalid"]+=1
        c["code_ok"]+=int(events==target and len(p)==int(d is not None))
        c["state_ok"]+=int(register==target)
        reset=held(a,b,400,399)
        assert reset==-1
        if d:
            assert len(p)==1 and p[0][1]==target
            c["latency"+str(p[0][0]-b)]+=1
            assert delivered(p,p[0][0]-1)==-1 and held(a,b,b-1)==-1
        data.append(dict(a=a,b=b,target=target,events=p,read=events,state=register,reset=reset))
    print("bounds, threshold, clearance",LOW,HIGH,THETA,THETA-LOW)
    print(c)
    with Path("work/part01.json").open("x") as f:
        json.dump(dict(totals=c,rows=data),f)


def check(action,g):
    audit=Audit()
    rows=json.loads(Path("work/part01.json").read_text())["rows"]
    for row,(a,b,d) in zip(rows,stimuli(),strict=True):
        assert [list(p) for p in packet(a,b)]==row["events"]
        for k in SLOTS:
            if (a==105 and abs(b-a-k)<=1) or (k in (LO,72,HI) and (d in (LO,72,HI,None))):
                audit.add(detector(k),stimulus(a,b),list(output(k,a,b)))
    audit.close(action,g)


if __name__=="__main__":
    if len(sys.argv)>1:
        check(*sys.argv[1:])
    else:
        survey()
