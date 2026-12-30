"""Supplementary channel bounds for constant nonnegative integer delays.

Exhaustive proof checks on user-X99. No receiver is trained. The local
deadline check factors over branches, including synthetic delay values up
to H+39. One fixed-size symbol is broadcast per step, with shared memory.
"""
from pathlib import Path
import collections
import itertools
import json
import numpy as np


def require(ok, label):
    if not ok:
        raise ValueError(label)


def partitions(low, high):
    bins = []
    if low==0:
        bins.append((0,0))
        low = 1
    while low<=high:
        bins.append((low,min(high,2*low-1)))
        low *= 2
    return bins


def lower(a, b):
    # At t=0 every pair of distinct rows has an identical local observation
    # at a path where optimal first actions cannot agree.
    targets=[lo for lo,hi in partitions(a,b)]
    probes=[max(1,2*h) for h in targets[:-1]]
    spare=[0]+probes
    require(len(spare)<=7,"witness size")
    rows={}
    for h in targets:
        delays = [h]+[p if p<=max(1,2*h) else 0 for p in probes]
        clock = max([0]+[d-l for d,l in zip(delays,spare)])
        deadline = max(h,max(delays)-h)
        require(clock==h and deadline<=39,"clock or deadline")
        require(all(1<=1+l+h-d<=641 for l,d in zip(spare,delays)),"witness bounds")
        rows[h]=(delays,deadline)
    for h,g in itertools.combinations(targets,2):
        j=1+targets.index(h)
        d=rows[h][0][j]
        require(d==rows[g][0][j] and d-h==rows[h][1]>0 and d<=g,"indistinguishable pair")
    if a!=b:
        # Even with a common termination notification, zero communication
        # fails. Path 1 must finish at different lengths at the same deadline.
        lengths=[]
        for h in (a,b):
            lag=[0,h,a+b]
            base=[1,1,b+1]
            clock=max([0]+[1+d-v for d,v in zip(lag,base)])
            require(clock==h and max(clock,max(lag)-clock)==b,"equal duration")
            lengths.append(base[0]+clock-lag[0])
        require(len(set(lengths))==2,"no shared information")
    return max(1+int(a!=b),len(targets))


def sequence(a,b,h,alphabet):
    # Only the symbol selecting a bin depends on the hidden value h.
    # Since bins are ordered, max(local bin) identifies the bin containing
    # the maximum. All other state is determined by the public transcript.
    low,high=a,b
    upper=[]
    symbols=[]
    for t in range(h+1):
        intervals=partitions(low,high)
        require(len(intervals)<=alphabet and low<=h-t<=high,"symbol count")
        chosen,=tuple(i for i,(l,u) in enumerate(intervals) if l<=h-t<=u)
        symbols.append(chosen)
        l,u=intervals[chosen]
        if h==t:
            require(l==u==0,"terminal zero")
            break
        require(0<l<=h-t<=u<2*l,"unsafe bin")
        upper.append(u)
        low,high=l-1,u-1
        require(0<=low<=high<=2*low,"next interval")
    return upper,symbols


def deadlines(h,upper):
    # All local delays for which max(H, delay-H) fits in 39 edit steps.
    # The local length is represented relative to its initial value.
    d=np.arange(h+40,dtype=np.int32)
    goal=h-d
    end=np.maximum(h,d-h)
    change=np.zeros_like(d)
    for t in range(39):
        error=d+change-min(h,t)
        if t<h:
            step=(error<=0).astype(np.int32)-(error>upper[t])
        else:
            step=-np.sign(error)
        before=np.abs(goal-change)
        change+=step
        left=np.abs(goal-change)
        require(np.all(before==left+np.abs(step)), "direction")
        require(np.all(left<=np.maximum(0,end-t-1)), "deadline")
    require(np.array_equal(change,goal),"terminal branch")
    return len(d)


def main():
    intervals=[]
    widths=collections.Counter()
    tests=0
    schedules={}
    for a in range(40):
        for b in range(a,40):
            alphabet=lower(a,b)
            bits=(alphabet-1).bit_length()
            require((bits<=1)==(b<=1 if a==0 else b<4*a),"one-bit criterion")
            widths[bits]+=1
            cases=[]
            for h in range(a,b+1):
                upper,symbols=sequence(a,b,h,alphabet)
                key=tuple(upper)
                if key not in schedules:
                    schedules[key]=deadlines(h,upper)
                tests+=schedules[key]
                cases.append(dict(h=h,symbols=symbols,upper=upper))
            intervals.append(dict(a=a,b=b,alphabet=alphabet,bits=bits,rows=cases))
    require(len(intervals)==820 and intervals[39]["alphabet"]==7,"coverage")
    coverage={}
    with np.load("../U05-07/domain/domain.npz",allow_pickle=False) as data:
        for code in ("12","16"):
            h=data["offset"+code]
            reserve=data["initial"]-1
            delta=data["shifts"+code]
            immediate=np.where(reserve==0,delta,0).max(axis=1)
            first=np.where(delta-reserve==h[:,None],reserve,1000).min(axis=1)
            coverage[code]=dict(hmin=int(h.min()),hmax=int(h.max()),cases=len(h),
                inside=int(((h>=4)&(h<=15)).sum()),initial_min=int(immediate.min()),
                limiting_reserve_max=int(first.max()), no_pause=int((immediate>=first).sum()))
    result=dict(ok=True,intervals=len(intervals),widths=dict(widths),cases=tests,
                schedules=len(schedules),coverage=coverage)
    print(result)
    with Path("domain/channel.json").open("x") as f:
        json.dump(dict(result,detail=intervals),f,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
