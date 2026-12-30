"""Audit unmodified saved records without invoking the original window scorer."""
from collections import Counter
import json
from pathlib import Path
from design import routes
from run import read
from stream import cases,MODES


def all_events(r,network):
    return [(t,m["label"]) for m,ts in zip(network["upper"],r["ticks"],strict=True) for t in ts]


def verify(records,net,meta):
    if any(v["ticks"] is None for v in records):
        return False
    # Match the entire multiset against the two expected discharges.
    if len(records)==1:
        answers=sorted(all_events(records[0],net))
    else:
        separate=[all_events(v,net) for v in records]
        if any(len(part)!=1 for part in separate):
            return False
        answers=separate[0]+separate[1]
    return len(answers)==2 and all(label==sign and 0<=tick-end<=80
               for (tick,label),end,sign in zip(answers,meta["ends"],meta["truth"],strict=True))


def audit(group):
    stats={}
    summary=json.loads(Path("work",group+".json").read_text())
    for i,t in enumerate(routes(group)):
        data=read(group,t["i"])
        success={}
        for row,(meta,inputs) in zip(data["stream"],cases(t),strict=True):
            assert row["meta"]==meta
            start=min(v[0] for v in inputs[1].values())
            for name in MODES:
                d=data["log"][-1][name]
                net=d["network"]
                k=name+"-"+str(meta["gap"])
                c=stats.setdefault(k,Counter())
                a,b,mix=row[name]["probes"]
                for key,probes in (("reset",[a,b]),("flow",[mix])):
                    flag=verify(probes,net,meta)
                    assert flag==row[name][key]["ok"]
                    tag=name+"-"+key+"-"+str(meta["gap"])
                    success.setdefault(tag,[]).append(flag)
                for field in ("hidden","ticks"):
                    if mix[field] is None or a[field] is None:
                        continue
                    for p,q in zip(a[field],mix[field],strict=True):
                        assert [v for v in p if v<start]==[v for v in q if v<start]
                if row[name]["flow"]["invalid"] or row[name]["reset"]["invalid"]:
                    c["invalid"]+=1
                    continue
                ends=meta["ends"]
                same=meta["edges"][0]==meta["edges"][1]
                continued=meta["truth"][0]==meta["truth"][1]
                c["pairs"]+=1
                c["first_after_start"]+=int(any(tick>=start for tick,y in all_events(a,net)))
                actual=all_events(mix,net)
                c["output_spikes"]+=len(actual)
                c["between"]+=sum(ends[0]+80<tick<ends[1] for tick,y in actual)
                c["tail"]+=sum(tick>ends[1]+80 for tick,y in actual)
                c["early"]+=sum(tick<ends[0] for tick,y in actual)
                c["last_rise"]=max(c["last_rise"],max((tick for tick,y in actual),default=-1))
                c["identical"]+=int(all(x+y==z for x,y,z in zip(a["ticks"],b["ticks"],mix["ticks"],strict=True)))
                ok=row[name]["flow"]["ok"]
                c["ok"]+=int(ok)
                c["same" if same else "diff"]+=int(ok)
                c["keep" if continued else "turn"]+=int(ok)
                c["noise" if meta["noise"] else "exact"]+=int(ok)
                if net["lower"]:
                    def fired(ts):
                        return [j for j,series in enumerate(ts) for tick in series]
                    expected=sorted(fired(a["hidden"])+fired(b["hidden"]))
                    got=fired(mix["hidden"])
                    c["bad_hidden"]+=int(got!=expected)
                    c["bad_hidden_fail"]+=int(got!=expected and not ok)
                    c["hidden_exact_fail"]+=int(not ok and all(x+y==z for x,y,z in zip(
                        a["hidden"],b["hidden"],mix["hidden"],strict=True)))
                    if not ok:
                        second=[j for j,ts in enumerate(b["hidden"]) for tick in ts]
                        assert len(second)==2 and len(set(second))==2
                        delta=min((abs(x-y) for x in mix["hidden"][second[0]]
                                   for y in mix["hidden"][second[1]]
                                   if ends[1]<=x<=ends[1]+80 and ends[1]<=y<=ends[1]+80),
                                  default=None)
                        is_miss=not row[name]["flow"]["windows"][1]["hit"]
                        if is_miss:
                            c["miss_without_both"]+=int(delta is None)
                            c["miss_with_both"]+=int(delta is not None)
                    c["hidden_extra"]+=sum((Counter(got)-Counter(expected)).values())
                    c["hidden_miss"]+=sum((Counter(expected)-Counter(got)).values())
        for tag,flags in success.items():
            assert len(flags)==24 and summary["flags"][tag][i]==all(flags)
    for k,c in stats.items():
        print(k,dict(c))


if __name__=="__main__":
    audit("part04")
