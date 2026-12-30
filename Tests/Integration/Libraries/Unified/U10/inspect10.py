"""Audit graph calls and emitted sequences on the native PulseLib runtime."""
from cascade import Queue
from output import fire,launch
from cases10 import readcases
from study10 import read
from matching import score
import sys


class Audit:
    def __init__(self):
        self.queue=Queue()
        self.requests=[]

    def add(self,m,x,expected):
        self.requests.append((self.queue.add(m,x),expected))

    def close(self,action,g):
        self.queue.verify(action,g)
        if action=="verify":
            assert self.queue.ticks([k for k,y in self.requests])==[y for k,y in self.requests]

    def model(self,d):
        assert launch(d["net"],[[] for group in d["net"]],self.add)==d["quiet"]
        for z in d["tests"]:
            got=launch(d["net"],z["starts"],self.add)
            assert got==z["got"] and score(z["want"],got)["ok"]==z["ok"]
        for group,lines in zip(d["history"],d["net"],strict=True):
            for h,state in zip(group,lines,strict=True):
                if h:
                    lengths,expected=h[-1]
                    proposal=dict(mode=state["mode"],values=lengths)
                    assert fire(proposal,[30],self.add)==[30+t for t in expected]


def inspect(action,g):
    audit=Audit()
    seen=set()
    for t in readcases(g):
        for name,models in read(g,t["i"]).items():
            for m,d in models.items():
                if m=="record":
                    continue
                tag=(m,d["accepted"],d["full"],any(x["extra"] for x in d["tests"]),
                     any(x["miss"] for x in d["tests"]))
                if t["i"]==1 or tag not in seen:
                    audit.model(d)
                    seen.add(tag)
    audit.close(action,g)


if __name__=="__main__":
    inspect(*sys.argv[1:])
