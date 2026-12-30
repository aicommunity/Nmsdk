"""Paired old-function audit and additional replay of pre-existing misses."""
from collections import Counter
import json
from pathlib import Path
import sys
from study import read, OLD
from active import submit
from physical import measure
from families import examples, trials


def audit(action, label):
    group="part"+label[-2:]
    folder=Path("work","native-"+label)
    count=0
    before=Counter()
    changes={}
    if action=="prepare":
        folder.mkdir()
    for i,tag,task in examples(group):
        data=read(group,i,tag)
        for src,item in data.items():
            _,_,_,test=trials(task,src)
            old={k:r for k,r in test.items() if k in OLD}
            initial=measure(item["parent"],old,item["theta"])
            before[src]+=bool(initial["errors"])
            for name,r in item["records"].items():
                lost=bool(OLD.intersection(r["test"]["errors"]))
                c=changes.setdefault(src+"-"+name,Counter())
                c["lost"]+=int(lost and not initial["errors"])
                c["gained"]+=int(bool(initial["errors"]) and not lost)
            if initial["errors"]:
                assert tag in ("repeat08","repeat06","distinct06","distinct04")
                seq=[(k,item["theta"],test[k][0]) for k in ("old","new","both")]
                for name,op in (("parent",item["parent"][1]),
                                ("added",item["records"]["difference" if group=="part02" else "known"]["op"])):
                    g=item["parent"][0],op
                    n,_=submit(action,folder,f"{i:03}-{tag}-{src}-{name}",g,seq)
                    count+=n
    if action=="prepare":
        print(dict(before),changes)
    if action=="verify":
        (folder/"counts.json").write_text(json.dumps(dict(arrivals=count,initial=before,changes=changes))+"\n")


if __name__=="__main__":
    audit(*sys.argv[1:])
