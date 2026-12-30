"""Event-driven readout. A frozen physical line has no target in it."""
from functools import lru_cache
import ctypes as C
from pathlib import Path
from physical import NO
from firing import spikes

dll=C.CDLL(str(Path(__file__).with_name("response.so").resolve()))
I,P,V=C.c_int,C.c_void_p,C.POINTER(C.c_int)
for name,types,result in [("start_line",[I,V,I],P),("end_line",[P],None),
                          ("present",[P,I,V],I),("lengths",[P,I,V],I)]:
    fn=getattr(dll,name)
    fn.argtypes,fn.restype=types,result


def vector(values):
    return (I*len(values))(*values)


def neuron(delays):
    # Positive lag fields enumerate distinct slots in the saved U05 format.
    # Only the actual number of relay elements governs propagation.
    n=len(delays)
    assert 1<=n<=27 and all(1<=d<=641 for d in delays)
    paths=[(1,21*(n-i),1,1,d) for i,d in enumerate(delays)]+[(2,0,1,1,1)]
    return dict(paths=paths,theta=.04/(n+1))


@lru_cache(maxsize=120000)
def emitted(delays,starts):
    m=neuron(delays)
    return tuple(spikes((m["paths"],NO),{1:starts,2:[]},m["theta"]))


def valid(starts):
    return (not starts or 0<=starts[0]<=starts[-1]<=780) and all(
        b-a>20 for a,b in zip(starts,starts[1:]))


def fire(state,starts,audit=None):
    if not valid(starts):
        return None
    mode=state["mode"]
    values=state["values"]
    if mode=="record":
        return sorted(t+d for d in values for t in starts)
    if not values:
        return []
    def cell(lengths,x):
        if not valid(x):
            return None
        ticks=list(emitted(tuple(lengths),tuple(x)))
        if audit is not None:
            audit(neuron(lengths),{1:list(x),2:[]},ticks)
        return ticks
    if mode=="mono":
        return cell(values,starts)
    assert mode in ("parallel","chain")
    out=[]
    current=starts
    for d in values:
        y=cell([d],current)
        if y is None:
            return None
        if mode=="chain":
            current=y
        out.extend(y)
    return sorted(out)


def size(s):
    n=len(s["values"])
    mono=s["mode"]=="mono"
    if s["mode"]=="record":
        return dict(cells=0,paths=0,relays=0,stored=n)
    cells=int(n>0) if mono else n
    return dict(cells=cells,paths=n+cells,relays=sum(s["values"])+cells,stored=0)


def train(target,method):
    # Each example supplies relative teacher times and one trigger at tick 30.
    mode={"fixed":"parallel","analytic":"parallel","direct":"mono"}.get(method,method)
    history=[]
    if method in ("record","analytic","direct","fixed"):
        if method=="record":
            values=target[:]
        elif method=="fixed":
            values=[1]*len(target)
        else:
            values=[t-16 for t in target]
            assert all(1<=d<=641 for d in values)
        return dict(state=dict(mode=mode,values=values),history=[],accepted=True)
    n=len(target)
    ptr=dll.start_line(n,vector(target),2)
    if not ptr:
        raise ValueError(target)
    buf=(I*n)()
    status=int(not n)
    try:
        while True:
            k=dll.lengths(ptr,n,buf)
            assert 0<=k<=n
            state=dict(mode=mode,values=list(buf[:k]))
            if status:
                return dict(state=state,history=history,accepted=status==1)
            raw=fire(state,[30])
            assert raw is not None and all(t>=30 for t in raw)
            actual=[t-30 for t in raw]
            history.append((state["values"],actual))
            status=dll.present(ptr,len(actual),vector(actual))
            assert status in (-1,0,1) and len(history)<=24*n
    finally:
        dll.end_line(ptr)


def total(states):
    values=[size(s) for s in states]
    return {k:sum(r[k] for r in values) for k in ("cells","paths","relays","stored")}


def launch(net,starts,audit=None):
    # net[class][line]. Coincident events are preserved with multiplicity.
    signals=[[] for s in net[0]]
    for lines,x in zip(net,starts,strict=True):
        for out,state in zip(signals,lines,strict=True):
            ticks=fire(state,x,audit)
            if ticks is None:
                return None
            out.extend(ticks)
    return [sorted(out) for out in signals]


def learn(targets,method):
    packs=[[train(ts,method) for ts in lines] for lines in targets]
    net=[[r["state"] for r in lines] for lines in packs]
    history=[[r["history"] for r in lines] for lines in packs]
    count=sum(len(h) for group in history for h in group)
    accepted=all(r["accepted"] for lines in packs for r in lines)
    quiet=launch(net,[[] for _ in net])
    assert quiet==[[] for s in net[0]]
    return dict(net=net,history=history,probes=count,accepted=accepted,
                quiet=quiet,**total([s for group in net for s in group]))


def shifted(pattern,start):
    return [[start+t for t in line] for line in pattern]
