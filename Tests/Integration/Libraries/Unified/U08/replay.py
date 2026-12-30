"""Paired native replay for admitted and rejected designs, without readmission."""
from pathlib import Path
import json
import sys
import numpy as np
from series import select, read, MODES, SIGNS
from motion import routes
from presented import train
from active import submit
from physical import NO


def replay(action,group):
    dst = Path("work","native-"+group)
    if action=="prepare":
        dst.mkdir()
    t = routes(group)[0]
    saved = read(group,t["i"])
    cases = select(group)
    trace_case = {"dev":"fold","part02":"fold","part03":"anchor","part04":"joint"}[group]
    total,steps,fits = 0,0,0
    for side,y in SIGNS.items():
        for code,(teach,test) in cases(t,y).items():
            if group=="dev" and (side!="direct" or code not in ("fold","number")):
                continue
            model = saved[side][code]
            history = model["history"]
            for mode in MODES:
                r = model[mode]
                th = r["cal"]["theta"] or 1.
                label = side+"-"+code+"-"+mode
                seq = [(k,th,x) for k,(x,z) in {**teach,**test}.items()]
                assert len(seq)==len(teach)+len(test)
                if group!="dev":
                    seq += [("cal"+k,1.,x) for k,(x,z) in teach.items()]
                graph = history[0 if mode=="unit" else -1],NO
                count,waves = submit(action,dst,label,graph,seq)
                total += count
                if waves and group!="dev":
                    trace = np.loadtxt(dst/label/"trace.tsv",skiprows=1,usecols=(2,)).reshape(-1,1600)
                    lo,hi = 0.,1.
                    for (k,(x,pos)),v in zip(teach.items(),trace[-len(teach):],strict=True):
                        if pos:
                            last = max(tick for stream in x.values() for tick in stream)
                            good,bad = max(v[last:last+501]),max(max(v[:last]),max(v[last+501:]))
                            hi=min(hi,good)
                        else:
                            good,bad = 0.,max(v)
                        lo=max(lo,bad)
                        assert np.max(np.abs(np.array([good,bad])-r["cal"]["peaks"][k]))<1e-10
                    assert abs(hi-r["cal"]["hi"])<1e-10 and abs(lo-r["cal"]["lo"])<1e-10
                    assert (lo < .5*lo+.5*hi < hi)==r["admit"]
                if waves and r["admit"]:
                    fits += 1
                    # Compare the stored predictions, not just the recomputed ones.
                    ticks = {**r["fit"]["ticks"],**r["check"]["ticks"]}
                    measured = {k:-1 for k in ticks}
                    with (dst/label/"trace.tsv").open() as f:
                        next(f)
                        for row in f:
                            k,tick,v,out = row.split()
                            if k in measured and measured[k]<0 and float(out)>.5:
                                measured[k]=int(tick)
                    assert ticks==measured
                if code==trace_case and mode=="grown":
                    n,_ = submit(action,dst,label+"-cold",graph,seq[:2]+seq[-2:])
                    total += n
            if code==trace_case and side=="direct":
                observed = []
                for i,paths in enumerate(history):
                    count,w = submit(action,dst,f"probe{i:02}",(paths,NO),
                                     [("target",1.,teach["target"][0])])
                    total += count
                    if w:
                        observed.append(w["target"])
                if observed:
                    again = train(teach["target"][0],observed)
                    assert json.loads(json.dumps(again)) == history
                    steps += len(again)
    if action=="verify":
        assert steps>0
        (dst/"counts.json").write_text(json.dumps(dict(arrivals=total,steps=steps,admitted=fits))+"\n")


if __name__=="__main__":
    replay(*sys.argv[1:])
