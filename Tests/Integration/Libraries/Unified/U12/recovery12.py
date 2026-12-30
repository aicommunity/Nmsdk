"""Descriptive analysis of recovery after opening part03, without tuning."""
from collections import Counter
import numpy as np
from study10 import read
from design12 import readcases
import json
from markers import detector,THETA
from firing import from_prediction
from net import voltage


def describe():
    m=detector(56)
    c=Counter()
    values=[]
    delayed=[]
    for t in readcases("part03"):
        data=read("part03v",t["i"])
        for r in data["rows"]:
            if r["part"]=="repeat":
                x={1:r["aa"],2:r["bb"]}
                u=voltage(m["paths"],x)
                v,levels=from_prediction(u,THETA)
                rises=np.flatnonzero(np.diff(levels,prepend=0)>0).tolist()
                assert rises==[tick for tick,k in r["signals"] if k==16]
                begin=r["bb"][1]
                end=begin+81
                before=u[begin:end].max()-THETA
                after=v[begin:end].max()-THETA
                values.append((before,after))
                c["above_without_correction"]+=int(before>=0)
                c["above_with_feedback"]+=int(after>=0)
                c["first_only"]+=int(len(rises)==1 and rises[0]<begin)
            elif r["part"]=="late":
                delayed.append(r["signals"][-1][0]-r["starts"]["actual"][-1][0])
            elif r["part"]=="crowded":
                ts=r["starts"]["actual"]
                c["crowded_start"]+=int(any(u==v and abs(a-b)<=20
                    for i,(a,u) in enumerate(ts) for b,v in ts[i+1:]))
    series=json.loads(open("work/part03.json").read())
    for k in ("pair24-class","pair56-class"):
        z=series["total"][k]
        print(k,"spurious per second",z['spurious']/(.08*z["n"]),
              "balanced",.5*(z['pos_ok']/z['pos']+z['neg_ok']/z['neg']))
    print("counts",c)
    print("margins",np.min(values,axis=0),np.max(values,axis=0))
    print("delayed trigger",len(delayed),min(delayed),max(delayed),np.mean(delayed))


if __name__=="__main__":
    describe()
