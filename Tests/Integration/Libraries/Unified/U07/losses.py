"""Additional descriptive replay of every loss for a deliberately displaced site."""
import json
from pathlib import Path
import sys
from study import read
from active import submit
from families import examples, trials


def main(action, name):
    folder=Path("work","native-"+name)
    if action=="prepare":
        folder.mkdir()
    count=0
    for i,tag,task in examples("part01"):
        data=read("part01",i,tag)
        for source,item in data.items():
            r=item["records"]["wrong"]
            if r["ok"]:
                continue
            _,_,train,test=trials(task,source)
            seq=[(k,item["theta"],test[k][0]) for k in r["test"]["errors"]]
            assert seq
            for key in ("wrong","known"):
                graph=item["parent"][0],item["records"][key]["op"]
                n,_=submit(action,folder,f"{i:03}-{tag}-{source}-{key}",graph,seq)
                count+=n
    if action=="verify":
        (folder/"counts.json").write_text(json.dumps(dict(arrivals=count))+"\n")


if __name__=="__main__":
    main(*sys.argv[1:])
