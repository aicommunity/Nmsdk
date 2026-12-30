"""Verify every stage of the interface. Input keys are kept as integers."""
from inspect10 import Audit
from coupled import inputs,route,channels,readcases,read,launch,MODES
from output import valid
import sys


def main(action,g):
    # Serialization drops Counter defaults for silent trials with no target.
    audit=Audit()
    seen=set()
    for t in readcases(g):
        d=read(g,t["i"])
        bank=d["steps"][-1]["network"]["upper"]
        net=d["generators"]["parallel"]["net"]
        for (part,x,truth,ends),row in zip(inputs(t),d["rows"],strict=True):
            assert (part,truth,ends)==(row["part"],row["truth"],row["ends"])
            actual=channels(route(bank,row["detectors"]))
            assert actual==row["starts"]["actual"]
            c=row["recognition"]
            scores=row["responses"]["parallel"]
            s=scores["actual"]["score"]
            tag=tuple(bool(c.get(k,0)) for k in ("absent","multiple","wrong","conflict","outside"))
            tag+=tuple(bool(s.get(k)) for k in ("ok","invalid","miss","extra","tail","wrong_line"))
            tag+=(s.get("relative_ok"),scores["ideal"]["score"]["ok"],scores["timed"]["score"]["ok"])
            if t["i"]!=1 and tag in seen:
                continue
            seen.add(tag)
            for m,ts in zip(bank,row["detectors"],strict=True):
                audit.add(m,x,ts)
            for k in MODES:
                starts=row["starts"][k]
                output=launch(net,starts,audit.add)
                assert output==scores[k]["got"]
                assert (output is None)==(not all(map(valid,starts)))
    audit.close(action,g)
    if action=="verify":
        print("signatures",len(seen),"calls",len(audit.requests),file=sys.stderr)


if __name__=="__main__":
    main(*sys.argv[1:])
