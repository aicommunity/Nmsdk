"""Cross-check classes, received codes and the active generator branches."""
import sys
from inspect10 import Audit
from combined import tests,readcases,read,sense,route,signed,trigger,state,SINGLE
from markers import SLOTS,LO,detector,packet
from stream import events


def tag(row):
    rec=row["rec"]
    signs=[bool(rec.get(v,0)) for v in ("absent","wrong","multiple","outside")]
    signs.extend([len(row["signals"])!=len(row["ds"])])
    for key in ("1","2"):
        z=row["answers"][key]["modes"]["actual"]["score"]
        signs.extend([z["invalid"],z["ok"],z.get("relative_ok")])
    return tuple(signs)


def sensors(audit,aa,bb,received):
    # Check every active contact, the theoretical coincidences, their
    # nearest neighbours, and both limiting contacts of the array.
    include={min(SLOTS),max(SLOTS)}
    for _,i in received:
        include.add(i+LO)
    for a,b in zip(aa,bb,strict=True):
        include.update(k for k in SLOTS if abs(a+k-b)<=1)
    x={1:aa,2:bb}
    for k in sorted(include):
        m=detector(k)
        active=events([m],x,{})[0]
        audit.add(m,x,active)
        assert [j for j,i in received if i+LO==k]==active


def verify(action,g):
    audit=Audit()
    seen=set()
    for t in readcases(g):
        d=read(g,t["i"])
        bank=d["steps"][-1]["network"]["upper"]
        for signals,row in zip(tests(t),d["rows"],strict=True):
            part,x,truth,ends,ds,aa,bb,other=signals
            assert (part,truth,ends,ds,aa,bb)==tuple(row[v] for v in ("part","truth","ends","ds","aa","bb"))
            signature=tag(row)
            if t["i"]!=1 and signature in seen:
                continue
            seen.add(signature)
            for m,ts in zip(bank,row["observed"],strict=True):
                audit.add(m,x,ts)
            live=signed(route(bank,row["observed"]))
            assert [list(p) for p in live]==row["starts"]["actual"]
            messages=sense(aa,bb)
            assert [list(p) for p in messages]==row["signals"]
            sensors(audit,aa,bb,messages)
            if part in SINGLE:
                donor=packet(aa[0],aa[0]+other)
                sensors(audit,aa,[aa[0]+other],donor)
            for key,entry in row["answers"].items():
                net=d["models"][key]["net"]
                for name,r in entry["modes"].items():
                    if name in ("memory","reset"):
                        y=state(net,live,aa[0],bb[0],name=="reset",audit.add)
                    else:
                        y=trigger(net,row["starts"].get(name,live),
                                  donor if name=="swapped" else messages,aa,
                                  name if name in ("first","wait") else "latest",audit.add)
                    assert y==r["got"]
    audit.close(action,g)
    if action=="verify":
        print("signatures",len(seen),"calls",len(audit.requests),file=sys.stderr)


if __name__=="__main__":
    verify(*sys.argv[1:])
