"""Evaluate the complete native waveforms and every discharge, including feedback."""
from pathlib import Path
import json
import sys
import numpy as np
from active import submit
from physical import NO
from firing import trace
from design import routes, episodes
from run import read
from net import paths_key


class Replay:
    def __init__(self,action,group):
        self.dst=Path("work","native-"+group)
        self.action=action
        if action=="prepare":
            self.dst.mkdir()
        self.arrivals=self.records=self.spikes=self.jobs=0
        self.error=0.

    def measure(self,label,paths,seq):
        assert len({k for k,th,x in seq})==len(seq)
        graph=paths,NO
        n,waves=submit(self.action,self.dst,label,graph,seq)
        self.arrivals+=n
        self.jobs+=1
        if not waves:
            return {}
        samples=np.loadtxt(self.dst/label/"trace.tsv",skiprows=1,usecols=(2,3)).reshape(-1,1600,2)
        result={}
        for (k,th,x),values in zip(seq,samples,strict=True):
            v,out=trace(graph,x,th)
            assert np.array_equal(out,values[:,1]),(label,k,"output")
            err=float(np.max(np.abs(v-values[:,0])))
            assert err<1e-10,(label,k,err)
            self.error=max(self.error,err)
            ticks=np.flatnonzero(np.diff(values[:,1],prepend=0)>0).tolist()
            self.spikes+=len(ticks)
            self.records+=1
            result[k]=ticks
        return result

    def close(self):
        if self.action=="verify":
            (self.dst/"counts.json").write_text(json.dumps(dict(arrivals=self.arrivals,
                jobs=self.jobs,records=self.records,spikes=self.spikes,worst=self.error))+"\n")


def sequential(action,group):
    t=routes(group)[0]
    saved=read(group,t["i"])
    replay=Replay(action,group)
    groups=episodes(t)
    design={}
    for j,d in enumerate(saved["log"]):
        if group=="dev" and j not in (0,3):
            continue
        examples={k:x for pair in groups[:j+1] for samples in pair for k,(x,y) in samples.items()}
        for name,state in d.items():
            for kind in ("models","proposal"):
                for m in state[kind]:
                    p=paths_key(m["paths"])
                    th=m["theta"] or 1.
                    data=design.setdefault(p,{})
                    for k,x in examples.items():
                        data[(k,th)]=x
    observed={}
    for i,(p,data) in enumerate(design.items()):
        seq=[(f"item{j:03}",th,x) for j,((k,th),x) in enumerate(data.items())]
        values=replay.measure(f"graph{i:02}",p,seq)
        if values:
            for j,(k,th) in enumerate(data):
                observed[p,th,k]=next(iter(values[f"item{j:03}"]),-1)
        if i==0:
            replay.measure("cold01",p,seq[:4])
    if observed:
        for j,d in enumerate(saved["log"]):
            if group=="dev" and j not in (0,3):
                continue
            for state in d.values():
                for k,r in state["check"].items():
                    ticks=[observed[paths_key(m["paths"]),m["theta"],k] for m in state["models"]]
                    assert ticks==r["ticks"]
    replay.close()


if __name__=="__main__":
    sequential(*sys.argv[1:])
