"""Pair costs and compare the actual intermediate structures after step audit."""
from collections import Counter
import json
from pathlib import Path
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def summarize(rows):
    summary={k:sum(r[k] for r in rows) for k in ("demonstrations","minimum_demonstrations",
        "excess_demonstrations","edits","added","removed","shortest_edits","excess_edits",
        "shift_steps","joint_steps","direction_changes")}
    summary.update(cases=len(rows), low=min(r["demonstrations"] for r in rows),
                   high=max(r["demonstrations"] for r in rows),
                   signals=dict(Counter(h["signal"] for r in rows for h in r["history"])),
                   optimal=sum(r["excess_demonstrations"]==r["excess_edits"]==0 for r in rows))
    return summary


def main(root):
    r=json.loads((root/"steps.json").read_text())
    require(r["ok"],"step audit")
    rows=r["models"]
    keys=sorted(k[1:] for k in rows if k.startswith("I"))
    require(len(keys)==40,"matched cases")
    cases={}
    for s in keys:
        v=rows["Q"+s]
        length,delta,H=v["direct"],v["shifts"],v["offset"]
        def trajectory(letter):
            return [q["before"] for q in rows[letter+s]["history"]]
        m,q=trajectory("M"),trajectory("Q")
        require(len(m)==len(q),"different durations")
        divergence=[i+1 for i,(x,y) in enumerate(zip(m,q,strict=True)) if x!=y]
        cases[s]=dict(equal=len(set(delta))==1,
                      later=not any(b==1 and d==H for b,d in zip(length,delta,strict=True)),
                      mixed=min(delta)<H<max(delta), offset=H, max_delay=max(delta),
                      MQ_different_at=divergence,
                      durations=[rows[t+s]["demonstrations"] for t in "ICAMQ"],
                      edits=[rows[t+s]["edits"] for t in "ICAMQ"])
    groups={}
    for name in ("all","first12","last08","equal","later","mixed","12","16"):
        def take(s):
            if name=="all":
                return True
            if name in ("first12","last08"):
                return (int(s[-2:])<=12)==(name=="first12")
            if name in ("12","16"):
                return s[:2]==name
            return cases[s][name]
        ks=[s for s in keys if take(s)]
        if ks:
            groups[name]={l:summarize([rows[l+s] for s in ks]) for l in "ICAMQ"}
            print(name, [(l,v["cases"],v["demonstrations"],v["edits"],v["joint_steps"])
                         for l,v in groups[name].items()])
    paired={}
    for x,y in ("IQ","CQ","AQ","MQ","CA","IA"):
        d=[rows[x+k]["demonstrations"]-rows[y+k]["demonstrations"] for k in keys]
        paired[x+y]=dict(first_faster=sum(t<0 for t in d),first_slower=sum(t>0 for t in d),
                         same=d.count(0),diff_min=min(d),diff_max=max(d))
    diff=[k for k in keys if cases[k]["MQ_different_at"]]
    result=dict(ok=True,groups=groups,cases=cases,pairs=paired,MQ_different=diff)
    print(paired)
    print("different intermediate lengths M/Q",len(diff),diff)
    with (root/"costs.json").open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
