"""Two output lines. Test changed assignments on separately trained copies."""
from collections import Counter
import sys
import time
from cases10 import classes,readcases
from study10 import run,save,read,add,finish,assess
from output import learn,shifted,launch
from matching import score

WAYS=("parallel","chain","analytic","record")


def work(job):
    g,t=job
    labels=classes(t)
    goals={"original":labels,"swapped":labels[::-1]}
    data={}
    for tag,targets in goals.items():
        data[tag]={}
        for m in WAYS:
            start=time.process_time()
            d=data[tag][m]=learn(targets,m)
            d["cpu"]=time.process_time()-start
    # Tests do not enter either training run. In particular no swapping at
    # inference. Compare the old wiring with the newly assigned sequences.
    for tag,targets in goals.items():
        for m,d in data[tag].items():
            tests=[]
            for j,target in enumerate(targets):
                for k in (t["onset"],195):
                    starts=[[],[]]
                    starts[j]=[k]
                    desired=shifted(target,k)
                    v=assess(d,desired,starts)
                    old=launch(data["original"][m]["net"],starts)
                    v["old_ok"]=score(desired,old)["ok"]
                    v["old_output"]=old
                    tests.append(v)
            d.update(tests=tests,full=d["accepted"] and all(z["ok"] for z in tests))
            if tag=="swapped":
                other=data["original"][m]["net"]
                assert other[::-1]==d["net"] and other[0]!=other[1]
    save(g,t,data)


def report(g):
    totals,flags={},{}
    for t in readcases(g):
        r=read(g,t["i"])
        for m in WAYS:
            flags.setdefault(m,[]).append(all(state[m]["full"] for state in r.values()))
            for tag,models in r.items():
                d=models[m]
                c=totals.setdefault(tag+"-"+m,Counter())
                add(c,d)
                c["unchanged"]+=sum(z["old_ok"] for z in d["tests"])
                c["firsts"]+=sum(bool(a and b) for z in d["tests"] for a,b in
                                zip(z["want"],z["got"],strict=True))
    for k,c in totals.items():
        print(k,*c.values())
    print(*next(iter(totals.values())))
    print("complete",[(k,sum(v)) for k,v in flags.items()])
    finish(g,dict(totals=totals,flags=flags),[("chain","parallel")])


if __name__=="__main__":
    run(*sys.argv[1:],worker=work)
    report(sys.argv[1])
