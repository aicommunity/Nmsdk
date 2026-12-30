"""Descriptive readback. Counts include both directions in each family."""
from collections import Counter
import sys
import numpy as np
from motion import routes
from series import select, read, SIGNS


def report(group):
    cases = select(group)
    counts, latencies, distinct = {},{},{}
    for t in routes(group):
        data = read(group,t["i"])
        for side,y in SIGNS.items():
            for code,(train,test) in cases(t,y).items():
                e = data[side][code]
                r,u = e["grown"],e["unit"]
                c = counts.setdefault(code,Counter())
                d = distinct.setdefault(code,set())
                lat = latencies.setdefault(code,[])
                d.add(len(set(tuple(tuple(ts) for ts in x.values()) for x,z in test.values())))
                c["max_probes"] = max(c["max_probes"],e["probes"])
                c["retained"] += int(u["ok"] and r["ok"])
                c["lost"] += int(u["ok"] and not r["ok"])
                c[side] += int(r["admit"])
                if r["admit"]:
                    assert r["cal"]["hi"]>r["cal"]["lo"]
                    if "normalshiftyes" in test:
                        tick = r["check"]["ticks"]["normalshiftyes"]
                        if tick>=0:
                            lat.append(tick-80)
                    c.update(r["check"]["errors"])
    for k,c in counts.items():
        v=latencies[k]
        print(k,sorted(distinct[k]),[min(v),float(np.median(v)),max(v)] if v else None,dict(c))


if __name__=="__main__":
    report(sys.argv[1])
