"""Learn from two presentations. No slot or donor is passed to propose()."""
from local import change, grow
from physical import measure
from study import arrivals, votes, select, shifted, setup, oracle, score, graph


def propose(parent, before, now, order, discharge, clock=None, strict=False, use_drift=True):
    # Each compartment sees just its own old contact, then a tentative
    # terminal of the winning input. No teacher lag or assignment is read.
    missing = votes(parent,before,now,discharge)
    slot, sites = select(missing,order)
    # Probe every registered input by pairing two complete traces through
    # a one-link test lead. Silent and irrelevant inputs are included.
    ports = {a:change(arrivals(now[a],1),arrivals(before[a],1)) for a in before}
    donors = [a for a,v in ports.items() if v["vote"]]
    result = dict(ports=ports, sites=sites, donors=donors, lost=missing,
                  attempts=2+2*len(ports), contacts=len(ports))
    if slot is None or len(donors)!=1 or (strict and len(sites)!=1):
        return None,None,None,dict(**result,trace=[])
    donor=donors[0]
    target=missing[slot]
    if clock is not None:
        offset=clock
    elif use_drift and target["measured"]:
        offset=target["drift"]
    elif use_drift and ports[donor]["measured"]:
        offset=-ports[donor]["drift"]
    else:
        offset=0

    def observe(d):
        added=change(arrivals(now[donor],d),arrivals(before[donor],d))
        assert added["vote"]
        return target["tick"]+offset,added["tick"]

    d,trace=grow(0,observe)
    result["attempts"]+=2*len(trace)
    return slot,donor,d,dict(**result,trace=trace,offset=offset)


def joint(task, source):
    env=setup(task,source)
    parent, train = env["parent"],env["train"]
    before=train["old"][0]
    delta=task["shift"]
    now=shifted(train["new"][0],delta)
    # Build every proposal before reading oracle indices for scoring.
    plans={}
    for name in ("free","strict","marked","clock","guard","uncorrected","synchronous"):
        post=-1 if name in ("free","strict") else env["spike"]
        current=train["new"][0] if name=="synchronous" else now
        slot, donor, d, detail=propose(parent,before,current,task["order"],post,
                                      delta if name=="clock" else None,
                                      strict=name=="strict",use_drift=name!="uncorrected")
        candidate=graph(parent,slot,donor,d)
        if name=="guard":
            # Only a single batch pass/fail is returned by the teacher.
            check={k:(shifted(x,delta) if k in ("new","both") else x,y) for k,(x,y) in train.items()}
            keep=not measure(candidate,check,env["theta"])["errors"]
            detail.update(accepted=keep,attempts=detail["attempts"]+len(check),
                          attempted=candidate[1])
            if not keep:
                candidate=parent
        plans[name]=(candidate,detail)
    index,ideal=oracle(task,env)
    plans["known"]=(graph(parent,index,task[source],ideal),dict(trace=[],attempts=0,contacts=0))
    records={}
    for name,(design,detail) in plans.items():
        kind,slot,addr,d,_=design[1]
        records[name]=score(env,design,exact=kind=="S" and slot==index,submitted=kind=="S",
                            aligned=kind=="S" and d==ideal,matched=addr==task[source],
                            eligible=detail.get("donors")==[task[source]],
                            probes=len(detail["trace"]),**detail)
    return dict(theta=env["theta"],parent=parent,spike=env["spike"],delay=ideal,target=index,
                shift=delta,records=records)
