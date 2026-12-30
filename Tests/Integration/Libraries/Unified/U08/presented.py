"""One C++ learner per positive demonstration. Only arrival trains enter C++."""
import ctypes as C
from pathlib import Path
from physical import NO, bounds, measure, size
from growth import grow
from local import vector

lib = C.CDLL(str(Path(__file__).with_name("presentation.so").resolve()))
I, Ptr = C.c_int, C.c_void_p
V = C.POINTER(I)
for name, ret, args in (
    ("open_pattern", Ptr, [I,V,V]), ("export_paths", I, [Ptr,I,V]),
    ("present", I, [Ptr,I,V,I,V]), ("close_pattern", None, [Ptr])):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = ret,args


def train(example, replay=None):
    # The first demonstration is observed through a unit lead on each line.
    initial = [(a,t+1) for a,ts in example.items() for t in ts]
    n = len(initial)
    p = lib.open_pattern(n,vector([a for a,t in initial]),vector([t for a,t in initial]))
    assert p
    history = []
    try:
        for i in range(20):
            spec = (I*(3*n))()
            ref = lib.export_paths(p,n,spec)
            assert ref>0
            graph, streams = [], []
            for j in range(n):
                addr, rank, delay = spec[3*j:3*j+3]
                seq = example[addr]
                # lag is documentation in the native graph format, not a teacher input.
                graph.append((addr,ref-1-seq[rank],1,1,delay))
                streams.append([tick+delay for tick in seq])
            if replay is not None:
                assert streams == replay[i]
                streams = replay[i]
            history.append(graph)
            flat = [v for stream in streams for v in stream]
            state = lib.present(p,n,vector(list(map(len,streams))),len(flat),vector(flat))
            assert state in (0,1,2)
            if state:
                assert state==1, "the admitted route range must fit the delay budget"
                break
        assert state==1
    finally:
        lib.close_pattern(p)
    # Independent reference from U05, including every update.
    reference, updates, reasons = grow("A",example)
    assert all(r in ("fixed","aligned") for r in reasons)
    assert history[1:]+history[-1:] == updates
    assert reference==graph and all(d==lag+1 for a,lag,l,c,d in graph)
    assert len(history)<=20 and max(x[-1] for x in graph)<=641
    return history


def assess(paths, teaching, test):
    graph = paths, NO
    cal = bounds(graph,teaching)
    theta = cal["theta"]
    record = dict(size=size(graph),cal=cal,admit=theta>0,ok=False)
    if not theta:
        return record
    fit = measure(graph,teaching,theta)
    assert not fit["errors"]
    scored = measure(graph,test,theta)
    record.update(fit=fit,check=scored,ok=not scored["errors"],
                  misses=sum(test[k][1] for k in scored["errors"]),
                  false=sum(not test[k][1] for k in scored["errors"]))
    return record


def detect(teaching,test):
    history = train(teaching["target"][0])
    increments = [sum(a[-1]!=b[-1] for a,b in zip(s,t,strict=True))
                  for s,t in zip(history,history[1:])]
    # Validation only after arrival-based growth. Unit is a separate control.
    return dict(history=history, changes=sum(increments), probes=len(history),
                calibration=len(teaching), steps=len(history)-1,
                unit=assess(history[0],teaching,test),
                grown=assess(history[-1],teaching,test))
