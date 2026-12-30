"""Stationary timing experiment for U05.08, executed on user-X99.

The input includes the initial paths and measured delays from U05.07.
Outputs do not represent new receiver measurements or new thresholds.
"""
import csv
import json
import sys
from pathlib import Path
import numpy as np
from settings import centers

HERE = Path("domain")
OLD = Path("../U05-07/domain")
ROOT = Path("work/series08")
ORDER = "ICAMQ"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def save(path, data):
    with (HERE/path).open("x") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def simulate(rule, base, shifts, samples):
    n = len(base)
    clock = np.zeros(n, dtype=np.int32)
    count = np.zeros(n, dtype=np.int32)
    adds, cuts, joint = count.copy(), count.copy(), count.copy()
    b = base.copy()
    out = {k: [] for k in samples}
    for t in range(1,41):
        error = shifts+b-base-clock[:,None]
        done = (error==0).all(axis=1)
        if rule == "I":
            signal = ((error>0) & (b==1)).any(axis=1).astype(np.int32)
        elif rule in "CA":
            signal = (error>=b).any(axis=1).astype(np.int32)
        elif rule=="M":
            signal = (error-b+1).max(axis=1).clip(min=0)
        elif rule=="Q":
            # Encode locally before reducing. searchsorted is zero for
            # nonpositive input and counts powers of two up to the input.
            signal = np.searchsorted([1,2,4,8,16,32,64],error-b+1,side="right").max(axis=1)
        else:
            raise ValueError(rule)
        for k,pos in samples.items():
            if not count[pos]:
                out[k].append([int(clock[pos]),int(signal[pos]),*b[pos].tolist()])
        count[done & (count==0)] = t
        if done.all():
            break
        rise = signal>0
        if rule in "IM":
            change = np.sign(signal[:,None]-error)
            if rule=="I":
                change[(b==1) & (change<0)] = 0
        elif rule=="C":
            change = -np.sign(error)
            change[rise] = 0
        else:
            increase = (error<rise[:,None].astype(np.int32))
            if rule=="A":
                decrease = (error>0) & ~rise[:,None]
            else:
                decrease = error>=np.left_shift(1,signal[:,None])
            change = increase.astype(np.int32)-decrease
        joint += rise & (change!=0).any(axis=1)
        adds += (change>0).sum(axis=1)
        cuts += (change<0).sum(axis=1)
        b += change
        clock += rise
        require(b.min()>=1 and b.max()<=641, "length limit")
    require((count>0).all(), "presentation limit")
    return clock,b,count,adds,cuts,joint,out


def evaluate(base, shifts, samples, code, prior=None):
    n = len(base)
    require(shifts.min()>=0 and shifts.max()<=39, "delay range")
    H = (shifts-base+1).max(axis=1).clip(min=0)
    D = shifts.max(axis=1)
    goal = base+H[:,None]-shifts
    distance = np.abs(goal-base)
    lower = 1+np.maximum(H,D-H)
    shortest = distance.sum(axis=1)
    require((H<=D).all() and (goal>=1).all() and (goal<=641).all(), "feasibility")
    if prior is not None:
        require(np.array_equal(H,prior["offset"+code]), "U05.07 clock")
    anchored = ((base==1)&(shifts==H[:,None])).any(axis=1)
    flags = {"all":np.ones(n,dtype=bool), "equal":np.ptp(shifts,axis=1)==0,
             "later":~anchored, "mixed":((goal>base).any(axis=1)&(goal<base).any(axis=1)),
             "no_cuts":H==D, "long_cut":D>2*H}
    results = dict(cases=n,offset_range=[int(H.min()),int(H.max())],
                   max_delay=int(D.max()),groups={},pairs={})
    overlap, arrays = {}, {}
    for rule in (ORDER if prior is not None else 'AMQ'):
        c,b,count,adds,cuts,joint,records = simulate(rule,base,shifts,samples)
        cost = adds+cuts
        require(np.array_equal(H,c) and np.array_equal(b,goal), rule+" endpoint")
        require((count>=lower).all() and (cost>=shortest).all(), rule+" bounds")
        if rule!="I":
            expected = (1+H+distance.max(axis=1) if rule=="C" else
                        1+D if rule=="A" else lower)
            require(np.array_equal(count,expected) and np.array_equal(cost,shortest),
                    rule+" formulae")
        if prior is not None and rule in "IC":
            for metric,values in (("edits",cost),("steps",count)):
                require(np.array_equal(prior[rule+code+metric],values), "U05.07 "+metric)
        arrays[rule+code+"steps"]=count
        arrays[rule+code+"edits"]=cost
        arrays[rule+code+"joint"]=joint
        for g,mask in flags.items():
            if not mask.any():
                continue
            row = results["groups"].setdefault(g,{})
            row[rule]=dict(cases=int(mask.sum()), demonstrations=int(count[mask].sum()),
                           minimum_time=int(lower[mask].sum()), at_minimum=int((count[mask]==lower[mask]).sum()),
                           edits=int(cost[mask].sum()), extra=int((cost-shortest)[mask].sum()),
                           added=int(adds[mask].sum()),removed=int(cuts[mask].sum()),joint=int(joint[mask].sum()),
                           min_steps=int(count[mask].min()),max_steps=int(count[mask].max()))
        for key,pos in samples.items():
            overlap[rule+code+key] = dict(shifts=shifts[pos].tolist(),history=records[key],
                                           edits=int(cost[pos]))
    for a,b in (("IQ","CQ","AQ","MQ","CA","IA") if prior is not None else ("AQ","MQ")):
        diff = arrays[a+code+"steps"]-arrays[b+code+"steps"]
        results["pairs"][a+b]=dict(first_faster=int((diff<0).sum()),first_slower=int((diff>0).sum()),
            equal=int((diff==0).sum()),min_difference=int(diff.min()),max_difference=int(diff.max()))
    return results,overlap,arrays


def synthetic():
    # The input order is also used by synthetic.cpp, with one-based IDs.
    from itertools import product
    rows=np.array(list(product(range(1,9),range(1,9),range(13),range(13))),dtype=np.int32)
    b,d=rows[:,:2],rows[:,2:]
    sizes=[1,2,4,8,16,32]
    h=[0,1,2,4,8,16,32,39]
    extra=np.array([[t]+[v if v<=max(1,2*t) else 0 for v in sizes] for t in h],dtype=np.int32)
    lengths=np.array([[1]+[v+1 for v in sizes]]*len(h),dtype=np.int32)
    examples={}
    groups={}
    for name,base,shifts,start in (("two",b,d,1),("seven",lengths,extra,1+len(rows))):
        sample={str(start+i):i for i in range(len(base))}
        result,records,_=evaluate(base,shifts,sample,"")
        groups[name]=result
        for key,v in records.items():
            if key[0] in "AMQ":
                examples[(int(key[1:]),key[0])]=v
    # Test the first-step distinguishability construction for 0..32.
    witnesses=[]
    for i in range(7):
        for j in range(i+1,7):
            p=max(1,2*h[i])
            k=1+sizes.index(p)
            remaining=max(h[i],max(extra[i])-h[i])
            require(extra[i,k]==extra[j,k]==p and p-h[i]==remaining and p<=h[j],
                    "first decision witness")
            witnesses.append([h[i],h[j],k+1])
    groups["distinct_pairs"]=witnesses
    return groups,examples


def run():
    report,overlap,combined={},{},{}
    with np.load(OLD/"domain.npz",allow_pickle=False) as prior:
        x,y=prior["x"],prior["y"]
        require(len(x)==len(y)==158801 and len(np.unique((x-61)*379+y-101))==len(x)
                and x.min()==61 and x.max()==479 and y.min()==101 and y.max()==479,"domain")
        samples={}
        for i in range(1,21):
            u,v=centers(i)[i]
            pos,=np.nonzero((x==u)&(y==v))[0]
            samples[f"{i:02d}"]=pos
        combined.update(x=x,y=y)
        for code in ("12","16"):
            item,sample,data=evaluate(prior["initial"],prior["shifts"+code],samples,code,prior)
            report[code]=item
            overlap.update(sample)
            combined.update(data)
            print(code,item["groups"]["all"],item["pairs"],flush=True)
    save("domain.json",dict(profiles=report,overlaps=overlap))
    with (HERE/"domain.npz").open("xb") as f:
        np.savez_compressed(f,**combined)
    theory,examples=synthetic()
    save("synthetic.json",theory)
    print("synthetic",len(examples),len(theory["distinct_pairs"]))


def check_vectors():
    theory,examples=synthetic()
    require(theory==json.loads((HERE/"synthetic.json").read_text()),"synthetic tables")
    lines,steps=0,0
    with (HERE/"synthetic.tsv").open() as f:
        for record in csv.DictReader(f,delimiter="\t"):
            label=(int(record["id"]),record["rule"])
            ref=examples.pop(label)
            v=[[int(y) for y in row.split(",")] for row in record["history"].split(";")]
            require(v==ref["history"] and int(record["offset"])==v[-1][0]
                    and len(v)==int(record["presentations"]) and ref["edits"]==int(record["edits"]),
                    label)
            lines+=1
            steps+=len(v)
    require(not examples,"missing C++ vectors")
    result=dict(ok=True,series=lines,steps=steps)
    print(result)
    save("vectors.json",result)


def check_overlap():
    theory=json.loads((HERE/"domain.json").read_text())["overlaps"]
    native=json.loads((ROOT/"steps.json").read_text())["models"]
    require(len(theory)==200 and set(theory)==set(native),"overlap")
    for k,item in theory.items():
        row=native[k]
        require(item["shifts"]==row["shifts"] and row["edits"]==item["edits"] and
                item["history"]==[[e["offset"],e["signal"],*e["before"]] for e in row["history"]],k)
    result=dict(ok=True,series=len(native),steps=sum(len(v["history"]) for v in theory.values()))
    print(result)
    save("checked.json",result)


if __name__=="__main__":
    {"--run":run,"--vectors":check_vectors,"--verify":check_overlap}[sys.argv[1]]()
