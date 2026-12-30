"""Cold and continuous recordings, every intermediate and output rising edge."""
import sys
from design import routes
from stream import cases,transmit,MODES,assess
from cascade import Queue
from run import read


def main(action,group):
    t=routes(group)[0]
    data=read(group,t["i"])
    queue=Queue()
    audit=[]
    for row,(meta,signals) in zip(data["stream"],cases(t),strict=True):
        assert meta==row["meta"]
        for name in MODES:
            d=data["log"][-1][name]
            assert d["accepted"]
            net=d["network"]
            lower,upper=net["lower"],net["upper"]
            probes=row[name]["probes"]
            assert assess(upper,meta,probes[:2])==row[name]["reset"]
            assert assess(upper,meta,probes[2:])==row[name]["flow"]
            for x,r in zip(signals,probes,strict=True):
                ii=[queue.add(m,x) for m in lower]
                lines=transmit(lower,r["hidden"]) if lower else x
                jj=[queue.add(m,lines) for m in upper] if lines is not None else None
                audit.append((lower,ii,lines,jj,r))
    queue.verify(action,group)
    if action=="verify":
        for lower,ii,lines,jj,r in audit:
            hidden=queue.ticks(ii)
            assert hidden==r["hidden"]
            if lower:
                assert transmit(lower,hidden)==lines
            assert (None if jj is None else queue.ticks(jj))==r["ticks"]


if __name__=="__main__":
    main(*sys.argv[1:])
