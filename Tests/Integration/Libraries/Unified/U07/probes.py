"""Replay all intermediate delay choices in a prespecified task."""
import json
from pathlib import Path
import sys
import numpy as np
from active import submit
from families import examples, trials
from study import read, graph
from local import change


def main(action, label):
    folder=Path("work","native-"+label)
    if action=="prepare":
        folder.mkdir()
    group="part02"
    i,tag,task=next(row for row in examples(group) if row[1]=="repeat06")
    state=read(group,i,tag)["busy"]
    index,addr=state["target"],task["busy"]
    _,_,train,_=trials(task,"busy")
    traces={k:v["trace"] for k,v in state["records"].items()
            if k in ("difference","direction","reward")}
    count,verified=0,0
    for d in sorted({p[0] for trace in traces.values() for p in trace}):
        g=graph(state["parent"], index, addr, d)
        seq=[("old",1.,train["old"][0]),("new",state["theta"],train["new"][0])]
        name=f"delay{d:03}"
        n,waves=submit(action,folder,name,g,seq)
        count+=n
        if not waves:
            continue
        old,new=waves["old"],waves["new"]
        a=change(old[index],new[index])["tick"]
        b=change(new[-1],old[-1])["tick"]
        trace=np.loadtxt(folder/name/"trace.tsv",dtype=str,skiprows=1)
        bit=int(np.any(trace[1600:,3].astype(float) > 0))
        expect={"difference":[a,b],"direction":[(a>b)-(a<b),0],"reward":[bit,0]}
        for k,history in traces.items():
            for delay,x,y in history:
                if d==delay:
                    assert expect[k]==[x,y],(d,k)
                    verified+=1
    if action=="verify":
        assert verified==sum(map(len,traces.values()))
        (folder/"counts.json").write_text(json.dumps(dict(arrivals=count,steps=verified))+"\n")


if __name__=="__main__":
    main(*sys.argv[1:])
