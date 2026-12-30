"""Training by repeated presentations. Inference uses only fixed path rows."""
import ctypes as C
from pathlib import Path
from output import fire,vector
from markers import SLOTS,packet,delivered,held

reader=C.CDLL(str(Path(__file__).with_name("gradient.so").resolve()))
I,V,P=C.c_int,C.POINTER(C.c_int),C.c_void_p
for k,args,out in (("new_row",[I],P),("release_row",[P],None),
                   ("advance_row",[P,I,V,V,V],I),("snapshot",[P,I,V],I)):
    f=getattr(reader,k)
    f.argtypes,f.restype=args,out


def cell(length,starts,audit=None):
    return fire(dict(mode="parallel",values=[length]),starts,audit)


def grow(samples):
    # Ordered teaching samples are (active contact, teacher time). The
    # actual potential and feedback determine every discharge.
    batch=sorted(samples)
    contacts=[i for i,t in batch]
    targets=[t for i,t in batch]
    assert len(set(contacts))==len(batch) and all(0<=i<len(SLOTS) for i in contacts)
    p=reader.new_row(len(SLOTS))
    if not p:
        raise ValueError("row")
    buf=(I*len(SLOTS))()
    history=[]
    try:
        while True:
            assert reader.snapshot(p,len(buf),buf)==len(history)
            actual=[]
            for k in contacts:
                y=cell(buf[k],[400])
                actual.append(y[0]-400 if len(y)==1 else -1)
            status=reader.advance_row(p,len(batch),vector(contacts),vector(targets),vector(actual))
            assert status in (-1,0,1)
            # Archive the first length, common step and observed times only.
            history.append([buf[0],buf[1]-buf[0],actual])
            if status:
                return dict(paths=list(buf) if status==1 else [],history=history,
                            accepted=status==1,contacts=contacts,targets=targets)
    finally:
        reader.release_row(p)


def response(net,requests,audit=None):
    # Each physical contact has its own output cell per committed row.
    # Multiple starts at one contact share the same cell and its feedback.
    pulses=[[],[]]
    starts={}
    for tick,channel,slot in requests:
        if slot>=0:
            starts.setdefault((channel,slot),[]).append(tick)
    for (channel,slot),times in starts.items():
        for row in net[channel]:
            spikes=cell(row[slot],sorted(times),audit)
            if spikes is None:
                return None
            pulses[channel].extend(spikes)
    return [sorted(p) for p in pulses]


def fit(examples):
    # A circuit for each class. Physical routing of the class to its
    # designated output line is fixed. Targets are supplied only in fit.
    net=[[],[]]
    attempts=[[],[]]
    for channel,batch in enumerate(examples):
        trials=[]
        for a,b,train in batch:
            idx=delivered(packet(a,b),400)
            assert idx==held(a,b,400) and idx>=0
            trials.append((idx,train))
        for j in range(len(trials[0][1])):
            item=grow([(k,seq[j]) for k,seq in trials])
            attempts[channel].append(item)
            if not item["accepted"]:
                break
            proposal=[group[:] for group in net]
            proposal[channel].append(item["paths"])
            for idx,train in trials:
                result=response(proposal,[(400,channel,idx)])
                assert result[channel]==[400+t for t in train[:j+1]] and not result[1-channel]
            net=proposal
    rows=[row for group in net for row in group]
    cost=dict(cells=sum(len(row) for row in rows),relays=sum(d+1 for row in rows for d in row),
              probes=sum(len(it["history"])*len(it["contacts"]) for group in attempts for it in group),
              checks=sum(len(it["contacts"]) for group in attempts for it in group if it["accepted"]))
    cost["paths"]=2*cost["cells"]
    accepted=all(len(group)==len(batch[0][2]) for group,batch in zip(net,examples,strict=True))
    return dict(net=net,attempts=attempts,accepted=accepted,cost=cost)


def run(net,starts,pulses,audit=None):
    # Signals, not an interval value, determine which contact is open.
    return response(net,[(t,c,delivered(pulses,t)) for t,c in starts],audit)


def state(net,starts,a,b,clear=False,audit=None):
    return response(net,[(t,c,held(a,b,t,t-1 if clear else -1)) for t,c in starts],audit)
