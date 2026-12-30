"""Evaluate the effect of shifting the teaching episode from actual arrivals."""
import json
from pathlib import Path
import sys
from study import read, shifted
from families import examples, trials
from active import submit
from local import change


def main(action, group):
    dst=Path("work","native-"+group)
    if action=="prepare":
        dst.mkdir()
    count, checks=0,0
    for i,tag,task in examples(group):
        if i!=1:
            break
        for src,item in read(group,i,tag).items():
            _,_,train,test=trials(task,src)
            seq=[("old",1.,train["old"][0]),("new",1.,shifted(train["new"][0],item["shift"])),
                 ("center",item["theta"],train["old"][0])]
            seq += [("fire"+k,item["theta"],x) for k,(x,y) in test.items()]
            done={}
            for name,r in item["records"].items():
                key=f"01-{tag}-{src}-{name}"
                g=item["parent"][0],r["op"]
                sig=tuple(r["op"])
                if sig not in done:
                    n,waves=submit(action,dst,key,g,seq)
                    done[sig]=waves
                    count+=n
                    if tag=="repeat06" and len(done)==1:
                        n,_=submit(action,dst,key+"-cold",g,seq[:3]+seq[-1:])
                        count+=n
                waves=done[sig]
                if not waves or name in ("known","synchronous"):
                    continue
                spike=-1 if name in ("free","strict") else item["spike"]
                for j,decision in enumerate(r["lost"]):
                    assert change(waves["old"][j],waves["new"][j],spike)==decision
                    checks+=1
                if r["submitted"]:
                    added=change(waves["new"][-1],waves["old"][-1])
                    assert added["tick"]==r["trace"][-1][2]
                    checks+=1
    if action=="verify":
        (dst/"counts.json").write_text(json.dumps(dict(arrivals=count,votes=checks))+"\n")


if __name__=="__main__":
    main(*sys.argv[1:])
