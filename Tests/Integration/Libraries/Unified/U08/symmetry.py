"""Post-control numerical audit. No threshold or reported task is changed."""
from pathlib import Path
import json
import sys
import numpy as np
from active import submit
from physical import predict, single, NO, TOL
from motion import routes
from series import SIGNS, read
from rotation import cases


def symmetric(paths,x):
    # Reordering the same six input contributions cannot affect their real sum.
    trains = sorted((tuple(x[a]),d) for a,_,_,_,d in paths)
    return sum(single(ts,d) for ts,d in trains)/len(trains)


def main(action,group):
    dst = Path("work","native-"+group)
    if action=="prepare":
        dst.mkdir()
    details = {}
    count, near, audits, worst = 0,0,0,0.
    for t in routes("part04"):
        for side,data in read("part04",t["i"]).items():
            exp = data["joint"]
            r,paths = exp["unit"],exp["history"][0]
            teach,held = cases(t,SIGNS[side])["joint"]
            a,b = teach["target"][0],teach["other"][0]
            va,vb = (predict((paths,NO),x) for x in (a,b))
            worst = max(worst,float(np.max(np.abs(va-vb))))
            assert np.array_equal(symmetric(paths,a),symmetric(paths,b))
            audits += 1
            if not r["admit"]:
                continue
            assert len(r["fit"]["sensitive"])==2 and len(r["check"]["sensitive"])==2
            th = r["cal"]["theta"]
            near += 1
            seq = [(f"{level}{i}",theta,x)
                   for level,theta in (("sub",1.),("low",th-TOL),("high",th+TOL))
                   for i,x in enumerate((a,b))]
            key = f"route{t['i']:03}-{side}"
            n,waves = submit(action,dst,key,(paths,NO),seq)
            count += n
            if waves:
                v = np.loadtxt(dst/key/"trace.tsv",usecols=(2,3),skiprows=1).reshape(6,1600,2)
                assert np.all(v[2:4,:,1].max(axis=1)>0) and not np.any(v[4:,:,1])
                peaks = v[:2,:,0].max(axis=1)
                details[key] = dict(positive=float(peaks[0]),negative=float(peaks[1]),
                                    native_gap=float(peaks[0]-peaks[1]),theta=th,
                                    numeric_gap=r["cal"]["hi"]-r["cal"]["lo"])
    if action=="verify":
        stats = dict(arrivals=count,checked=audits,sensitive=near,worst=worst,
                     max_native_gap=max(abs(r["native_gap"]) for r in details.values()),
                     max_numeric_gap=max(abs(r["numeric_gap"]) for r in details.values()))
        (dst/"counts.json").write_text(json.dumps(stats)+"\n")
        (Path("work")/"symmetry.json").write_text(json.dumps(details,indent=1)+"\n")


if __name__=="__main__":
    main(*sys.argv[1:])
