"""An alternative training law, keeping the learner and every input unchanged."""
from collections import Counter
import sys
import time
from learn11 import inputs,training,assess,placed,desired,batch,summarize
from study10 import save,read
from wiring import cell,fit,run
from markers import packet
from matching import score
from cases11 import readcases
from check11 import known
from inspect10 import Audit


def challenge(t):
    begin=time.process_time()
    task=training(t,2)
    model=fit(task)
    elapsed=time.process_time()-begin
    old=fit(training(t,1))
    changed=training(t,2)
    for group in changed:
        group[1][2][1]+=8
    negative=fit(changed)
    # No training after opening any of these controls.
    rows=assess(t,2,model,task)
    for r,(_,d,other,ch,a,start) in zip(rows,inputs(t),strict=True):
        pulses=packet(a,a+d)
        donor=packet(a,a+other)
        (time0,port0),=pulses
        (time1,port1),=donor
        assert max(time0,time1)<start
        starts=[(start,ch)]
        addr=run(model["net"],starts,[(time0,port1)])
        time_only=run(model["net"],starts,[(time1,port0)])
        frozen=run(old["net"],starts,pulses)
        expect=placed(ch,desired(t,ch,other,2),start)
        r.update(address=addr,time_only=time_only,frozen=frozen)
        r["control"].update(address_donor=score(expect,addr)["ok"],
                            time_original=score(r["want"],time_only)["ok"],
                            address_original=score(r["want"],addr)["ok"],
                            time_donor=score(expect,time_only)["ok"],
                            old_ok=score(r["want"],frozen)["ok"])
    return dict(model=model,old=old,negative=negative,rows=rows,rule=2,cpu=elapsed)


def work(job):
    g,t,rule=job
    save(g,t,challenge(t))


def changes(t,saved):
    c=Counter()
    for channel,rows in enumerate(saved["model"]["net"]):
        old=saved["old"]["net"][channel]
        c["old_valid"]+=int(len(old)==3)
        c["negative_rows"]+=len(saved["negative"]["net"][channel])
        for j,r in enumerate(rows):
            assert all(y-x==r[1]-r[0] for x,y in zip(r,r[1:]))
            c["step"+str(j+1).zfill(2)+"_"+str(r[1]-r[0]).zfill(2)]+=1
            if j<len(old):
                c["changed"+str(j+1).zfill(2)]+=sum(x!=y for x,y in zip(r,old[j],strict=True))
    c["negative_accepted"]+=saved["negative"]["accepted"]
    return c


def verify(action,g):
    audit=Audit()
    seen=set()
    for t in readcases(g):
        saved=read(g,t["i"])
        tag=(saved["model"]["accepted"],all(r["scores"]["events"]["ok"] for r in saved["rows"]),
             all(r["control"]["donor"] for r in saved["rows"]),saved["negative"]["accepted"])
        if tag in seen:
            continue
        seen.add(tag)
        known(audit,t,saved)
        for group in saved["negative"]["attempts"]:
            item=group[-1]
            offset,pitch,measured=item["history"][-1]
            for k,tick in zip(item["contacts"],measured,strict=True):
                assert cell(offset+pitch*k,[400],audit.add)==[400+tick]
        for r,(_,d,other,ch,a,start) in zip(saved["rows"],inputs(t),strict=True):
            (k,i),=packet(a,a+d)
            (l,j),=packet(a,a+other)
            starts=[(start,ch)]
            for name,signal in (("address",[(k,j)]),("time_only",[(l,i)])):
                assert run(saved["model"]["net"],starts,signal,audit.add)==r[name]
            assert run(saved["old"]["net"],starts,[(k,i)],audit.add)==r["frozen"]
    audit.close(action,g)


if __name__=="__main__":
    if sys.argv[1] in ("prepare","verify"):
        verify(*sys.argv[1:])
    else:
        batch(*sys.argv[1:],rule=2,fn=work)
        summarize(sys.argv[1],2,changes)
