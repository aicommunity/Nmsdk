"""Paired trial allocation for the 25 ms comparison. No simulation or outcome input."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import (guard,historical,controls,dist,read,sha,write,require,panel,
                                             ARMS)
from TimeLearner.limits.cycle_gate import guard_panel

CURRENT='7257b9b5a48327c7966cdeaaedb5e746d8efb0d8e16a4e267f827c035ad2bec8'
PRIOR='c1e59dd63c92efef6ba3c9b35b3f3752a3b21d3425cef4b07bbab4689e087cfe'
N=16
METHODS=['base','fixed','joint','structure']
HOSTS=[17,11,12,4]


def groups(i):
    # All targets carry the four-way presentation experiment. Other
    # comparisons are separate secondary strata, fixed before enrolment.
    result=['DT3','AT3']
    if i<4:
        result+=['DT2','AT2']
    if 4<=i<8:
        result+=['DE2','AE2','DE3','AE3']
    return result


def variants(a):
    choices=list(METHODS)
    if a.startswith('D'):
        choices.append('previous')
    return choices


def prior(folder):
    old,targets=historical(folder)
    lock=read(folder/'lock.json')
    for i in range(1,21):
        filename=f'sealed/L{i:02}.json'
        require(sha(folder/filename)==lock['files'][filename],'earlier register')
        s,h=read(folder/filename)
        old.update(guard(s,h,old,targets))
        targets.add(tuple(s['target']))
    return old,targets


def code(x):
    return sha256(json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def allocate(folder,seed):
    forbidden,centers=prior(folder)
    rng=random.Random(seed)
    universe=[(20,x,y,520) for x in range(60,441) for y in range(x+40,481)]
    def short(t):
        return min(b-a for a,b in zip(t,t[1:]))<=60
    pools=[[t for t in universe if short(t)==flag] for flag in (False,True)]
    result=[]
    for i in range(N):
        for attempt in range(1,10001):
            t=rng.choice(pools[i%2])
            if any(dist(t,x)<=20 for x in centers) or not controls(t).isdisjoint(forbidden):
                continue
            used=forbidden|controls(t)
            strata=[[],[],[]]
            for x in universe:
                if x not in used:
                    d=dist(x,t)
                    if 2<=d<=10:
                        strata[0].append(x)
                    elif 30<=d<=40:
                        strata[1].append(x)
                    elif d>40:
                        strata[2].append(x)
            if all(len(x)>=n for x,n in zip(strata,[26,16,17])):
                break
        else:
            raise ValueError('no eligible target')
        p=rng.sample(strata[0],26)
        q=rng.sample(strata[2],17)
        order=ARMS[i%8:]+ARMS[:i%8]
        nodes={}
        for arm in order:
            m,r,v=arm
            nodes[arm]=([17,11,11,17] if m=='D' else [12,4,4,12])[(i+int(v=='2'))%4]
        s=dict(name=f'G{i+1:02}',target=list(t),cal=dict(E=[list(q[0])],T=[list(q[0]),list(p[0])]),
               nodes=nodes,order=order,draw=attempt)
        h=dict(near=list(map(list,p[1:17])),boundary=list(map(list,rng.sample(strata[1],16))),
               remote=list(map(list,q[1:])),positive=list(map(list,p[17:])),seed=rng.getrandbits(31))
        forbidden.update(guard(s,h,forbidden,centers))
        centers.add(t)
        result.append((s,h))
    return result


def manifest(path):
    return {f.relative_to(path).as_posix():sha(f) for f in sorted(path.rglob('*'))
            if f.is_file() and f!=path/'lock.json'}


def seal(root,prior_path,registration):
    require(not root.exists(),'existing trial')
    seed=os.urandom(32).hex()
    series=allocate(prior_path,seed)
    root.mkdir()
    box=root/'sealed'
    box.mkdir(mode=0o700)
    write(box/'seed.json',seed)
    tasks={n:[] for n in HOSTS}
    for i,(s,h) in enumerate(series):
        write(box/(s['name']+'.json'),[s,h])
        for a in groups(i):
            tasks[s['nodes'][a]].append([s,a])
            data=guard_panel(s,a,dict(inputs=panel(h,a[1]),seed=h['seed']))
            for v in variants(a):
                write(box/(s['name']+a+'-'+v+'.closed'),data)
    for n,rows in tasks.items():
        write(root/f'node{n}.json',rows)
    (root/'protocol.md').write_bytes(registration.read_bytes())
    write(root/'lock.json',dict(files=manifest(root),allocator=sha(Path(__file__)),
                                 old=sha(prior_path/'lock.json'),binary=CURRENT,previous=PRIOR))
    print('lock',sha(root/'lock.json'))
    for n in HOSTS:
        print(n,len(tasks[n]),sha(root/f'node{n}.json'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('prior',type=Path)
    p.add_argument('registration',type=Path)
    a=p.parse_args()
    seal(a.root,a.prior,a.registration)
