"""Audit marker responses, actual contacts, controls and output cells."""
import sys
from cases11 import readcases
from study10 import read
from markers import SLOTS,LO,HI,detector,stimulus,output,packet
from wiring import run,state
from learn11 import inputs
from inspect10 import Audit


def marker_check(audit,a,b,all_cells=False):
    for k in SLOTS:
        if all_cells or abs(a+k-b)<=1:
            audit.add(detector(k),stimulus(a,b),list(output(k,a,b)))


def known(audit,t,saved):
    net=saved["model"]["net"]
    for row,(group,d,other,ch,a,start) in zip(saved["rows"],inputs(t),strict=True):
        assert (row["a"],row["start"],row["ch"])==(a,start,ch)
        b=a+d
        marker_check(audit,a,b)
        assert [list(p) for p in packet(a,b)]==row["events"]
        starts=[(start,ch)]
        assert run(net,starts,packet(a,b),audit.add)==row["got"]["events"]
        assert state(net,starts,a,b,False,audit.add)==row["got"]["memory"]
        marker_check(audit,a,a+other)
        assert run(net,starts,packet(a,a+other),audit.add)==row["swap"]
        assert run(net,[(start,1-ch)],packet(a,b),audit.add)==row["wrong"]
    for group in net:
        for line in group:
            from wiring import cell
            assert cell(line[0],[],audit.add)==[]


def verify(action,g):
    audit=Audit()
    seen=set()
    for t in readcases(g):
        saved=read(g,t["i"])
        tag=(saved["model"]["accepted"],all(r["scores"]["events"]["ok"] for r in saved["rows"]),
             all(r["control"]["donor"] for r in saved["rows"]))
        if tag not in seen:
            known(audit,t,saved)
            seen.add(tag)
    audit.close(action,g)


if __name__=="__main__":
    verify(*sys.argv[1:])
