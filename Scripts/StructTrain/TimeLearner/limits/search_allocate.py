"""Prospective paired series. Draw once after registration, before dispatching teaching jobs."""
import argparse
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.cycle_allocate import manifest,code
from TimeLearner.limits.independent import dist,controls,guard,panel
from TimeLearner.limits.search_fit import BINARY,read,sha,write,require,reserved_neighbours,contract
from TimeLearner.limits.search_probe import validate


def reserve(pools,old,centers,design,rng):
    """Shuffle within each stratum, then take the first jointly feasible allocation.

    The exact-only targets never receive the radius 10/30 teaching ring, and
    tolerant targets never receive the radius 1 ring. Protect every real ring,
    including both held-out one-tick neighbours, against all previous exposures.
    """
    from TimeLearner.limits.independent import labelled_controls,RULE
    strata=[(next(iter(plan['nodes']))[1],i%2) for i,plan in enumerate(design['assignments'])]
    groups=list(dict.fromkeys(strata))
    required=[strata.count(g) for g in groups]
    possible=[[t for t in pool if all(dist(t,x)>20 for x in centers)] for pool in pools]
    entries=[]
    masks=[]
    for rule,p in groups:
        pool=[]
        for t in possible[p]:
            ring={x for x,y in labelled_controls(t,RULE[rule])[0]}
            if ring.isdisjoint(old):
                pool.append((t,ring))
        rng.shuffle(pool)
        masks.append(((1<<len(pool))-1)<<len(entries))
        entries.extend(pool)

    # Partition by mutually incompatible sets to bound the number of placements.
    # A branch is rejected solely on geometry, never on a training outcome.
    edges={}
    def neighbours(i):
        if i not in edges:
            t,ring=entries[i]
            edges[i]=sum(1<<j for j,(s,other) in enumerate(entries)
                         if dist(s,t)>20 and ring.isdisjoint(other))
        return edges[i]

    def enough(mask,low):
        count=0
        while mask and count<low:
            count+=1
            rest=mask
            while rest:
                bit=rest&-rest
                mask^=bit
                rest &= ~bit & ~neighbours(bit.bit_length()-1)
        return count>=low

    def choose(active,needs):
        indices=[i for i,n in enumerate(needs) if n]
        if not indices:
            return []
        k=min(indices,key=lambda i:bin(active&masks[i]).count('1')/needs[i])
        pool=active&masks[k]
        reduced=needs[:]
        reduced[k]-=1
        while pool:
            if not enough(pool,needs[k]):
                return None
            bit=pool&-pool
            i=bit.bit_length()-1
            active^=bit
            pool^=bit
            tail=choose(active&neighbours(i),reduced)
            if tail is not None:
                return [(groups[k],entries[i])]+tail
        return None

    chosen=choose((1<<len(entries))-1,required)
    require(chosen is not None,'infeasible placement')
    queues={g:iter([entry for group,entry in chosen if group==g]) for g in groups}
    return [next(queues[g]) for g in strata]


def draw(exposure,design,seed):
    rng=random.Random(seed)
    old={tuple(x) for x in exposure['registered']+exposure['additional']}
    centers={tuple(x) for x in exposure['centers']}
    require(centers.issubset(old),'unknown centre')
    universe=[(20,x,y,520) for x in range(60,441) for y in range(x+40,481)]
    pools=[[t for t in universe if (min(y-x for x,y in zip(t,t[1:]))<=60)==flag] for flag in (False,True)]
    result=[]
    signatures=set()
    ordered=reserve(pools,old,centers,design,rng)
    occupied=old.union(*(ring for _,ring in ordered))
    for i,(t,ring) in enumerate(ordered):
        plan=design['assignments'][i]
        attempt=1
        require(ring.isdisjoint(old) and all(dist(t,x)>20 for x in centers),'repeated assignment')
        used=occupied|old|controls(t)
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
        # The legacy guard synthesizes two teaching rings. It must not
        # reserve a fictitious ring for a task that never uses it.
        virtual=controls(t)-ring
        actual=guard(guard_spec,hidden,old-virtual,centers)-virtual
        require(actual.isdisjoint(old) and ring.issubset(actual),'prior input')
        old.update(actual)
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
                require(observed.issubset(actual) and set(map(tuple,pkt['inputs'])).issubset(actual),
                        'unregistered exposure')
                require(observed.isdisjoint(map(tuple,pkt['inputs'])),'student saw withheld probe')
        result.append((spec,hidden,attempt))
    return result


def seal(root,reg,record,protocol,committed_seed):
    design=read(reg)
    require(not root.exists() and design['binary']==BINARY and design['exposure']==sha(record) and
            design['protocol']==sha(protocol),'changed registration')
    root.mkdir()
    box=root/'sealed'
    box.mkdir(mode=0o700)
    for source in (reg,record,protocol):
        (root/source.name).write_bytes(source.read_bytes())
    seed=read(committed_seed)
    require(isinstance(seed,str) and len(bytes.fromhex(seed))==32,'original seed')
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
    p.add_argument('committed_seed',type=Path)
    a=p.parse_args()
    seal(a.root,a.registration,a.exposure,a.protocol,a.committed_seed)
