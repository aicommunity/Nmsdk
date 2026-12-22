"""Prospective paired series. Draw once after registration, before dispatching teaching jobs."""
import argparse
import os
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import manifest,code
from TimeLearner.limits.independent import dist,controls,guard,panel
from TimeLearner.limits.search_fit import BINARY,read,sha,write,require,reserved_neighbours,contract
from TimeLearner.limits.search_probe import validate


def draw(exposure,design,seed):
    rng=random.Random(seed)
    old={tuple(x) for x in exposure['registered']+exposure['additional']}
    centers={tuple(x) for x in exposure['centers']}
    require(centers.issubset(old),'unknown centre')
    universe=[(20,x,y,520) for x in range(60,441) for y in range(x+40,481)]
    pools=[[t for t in universe if (min(y-x for x,y in zip(t,t[1:]))<=60)==flag] for flag in (False,True)]
    result=[]
    signatures=set()
    for i,plan in enumerate(design['assignments']):
        for attempt in range(1,10001):
            t=rng.choice(pools[i%2])
            if any(dist(t,x)<=20 for x in centers) or not controls(t).isdisjoint(old):
                continue
            used=old|controls(t)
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
        spec=dict(name=f'H{i+1:02}',target=list(t),cal=dict(E=[list(q[0])],T=[list(q[0]),list(p[0])]),
                  nodes=plan['nodes'],order_seed=rng.getrandbits(31))
        hidden=dict(near=list(map(list,p[1:17])),boundary=list(map(list,rng.sample(strata[1],16))),
                    remote=list(map(list,q[1:])),positive=list(map(list,p[17:])),seed=rng.getrandbits(31))
        # Reserve even unused positions from the older, wider design. The two nearest
        # exact negatives are drawn from the original radius-one ring and removed
        # from every presentation training set for that dedicated exact target.
        from TimeLearner.limits.independent import ARMS
        guard_spec=dict(spec,nodes={a:17 for a in ARMS})
        old.update(guard(guard_spec,hidden,old,centers))
        centers.add(t)
        require({hidden['seed'],hidden['seed']^0x40000000}.isdisjoint(signatures),'duplicate stream seed')
        signatures.update((hidden['seed'],hidden['seed']^0x40000000))
        exact=any(a[1]=='E' for a in spec['nodes'])
        require(all((a[1]=='E')==exact for a in spec['nodes']),'shared exact target')
        if exact:
            hidden['near'][:2]=list(map(list,reserved_neighbours(spec)))
        require(set(plan['arms'])==set(spec['nodes']),'assignment')
        for a,modes in plan['arms'].items():
            pkt=validate(spec,a,dict(inputs=panel(hidden,a[1]),seed=hidden['seed']))
            require(modes[:2]==['h_base','h_fixed'] and len(modes)==len(set(modes)),'mandatory comparisons')
            for mode in modes:
                if mode=='h_fixed':
                    continue
                job=contract(spec,a,mode,BINARY)
                from TimeLearner.limits.labelled_reader import design as teacher
                observed={tuple(x['ticks']) for x in teacher(job)[0]}
                require(observed.isdisjoint(map(tuple,pkt['inputs'])),'student saw withheld probe')
        result.append((spec,hidden,attempt))
    return result


def seal(root,reg,record,protocol):
    design=read(reg)
    require(not root.exists() and design['binary']==BINARY and design['exposure']==sha(record) and
            design['protocol']==sha(protocol),'changed registration')
    root.mkdir()
    box=root/'sealed'
    box.mkdir(mode=0o700)
    for source in (reg,record,protocol):
        (root/source.name).write_bytes(source.read_bytes())
    seed=os.urandom(32).hex()
    write(box/'seed.json',seed)
    jobs={n:[] for n in (17,11,4,12)}
    for plan,(spec,h,attempt) in zip(design['assignments'],draw(read(record),design,seed)):
        write(box/(spec['name']+'.json'),[spec,h,attempt])
        for a,modes in plan['arms'].items():
            jobs[spec['nodes'][a]].append([spec,a,modes])
            for mode in modes:
                write(box/(spec['name']+a+'-'+mode+'.closed'),dict(inputs=panel(h,a[1]),seed=h['seed']))
    for node,tasks in jobs.items():
        dest=root/f'node{node}.json'
        write(dest,tasks)
        print(node,len(tasks),sha(dest))
    write(root/'lock.json',dict(files=manifest(root),binary=BINARY,allocator=sha(Path(__file__))))
    print(sha(root/'lock.json'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','registration','exposure','protocol'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    seal(a.root,a.registration,a.exposure,a.protocol)
