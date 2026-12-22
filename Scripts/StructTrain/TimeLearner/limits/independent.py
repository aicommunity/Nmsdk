"""Limits L09. Run on a separate allocator. No NeuroModeler calls or outcome input."""
import argparse
import copy
import json
import os
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_allocation import (verify_seal,training_controls,early_probes,
    middle_controls,labelled_controls)
from TimeLearner.common_temporal_comparison import packet,require
from TimeLearner.packet_project_worker import sha,write
from TimeLearner.limits.protocol import EXACT,TOLERANT,fixed,YES,NO
from TimeLearner.limits.development import task
from TimeLearner.limits.labelled_reader import design

VERSION='334725d5d202a8023ea4890234847e63f09d6a3d'
PULSE='1c69c2c54fbb7e88af5677d2a8bfc695a6e5eeec'
BIN='502a584138f6f5bbff4ffb092a6d0ff67cb07352f24f81e59e34b767b2e1ce63'
ARMS=['AE2','DT3','DE2','AT3','DT2','AE3','AT2','DE3']
RULE={'E':EXACT,'T':TOLERANT}
NODES=[12,17,12,11,17,12,17,12]
SLOTS=20
DEVELOPMENT='ed0b9a77336e8e6f3b4dbde9fa4ed553468284571a35cecfe1d027de4c189bfd'
REGISTRY='002bde9c8114003ef001e18e1248f3515f0cd0024490493ceb5f6714504069a9'


def read(path):
    return json.loads(path.read_bytes())


def identity(t):
    t=tuple(t)
    return tuple(i-t[0]+20 for i in t)


def historical(folder):
    root=folder/'history/sealed'
    require(sha(root/'commitment.json')==REGISTRY and sha(folder/'prior9.json')==DEVELOPMENT,
            'unverified history')
    d,h=verify_seal(root,read(root/'commitment.json'))
    t=d.target.ticks
    old={identity(q.ticks) for q in [*h,*d.calibration,*d.test,*training_controls(t),
                                     *early_probes(t),*middle_controls(t)]}
    targets={identity(x) for x in read(root/'allocation.json')['declaration']['distant_from']}
    targets.update([t,(20,60,100,520),(20,187,353,520)])
    old.update(targets)
    old.update(identity(x) for x,_ in read(folder/'prior9.json')['rows'])
    return old,targets


def dist(t,x):
    return max(abs(a-b) for a,b in zip(t,x))


def controls(t):
    return {p for rule in RULE.values() for p,label in labelled_controls(t,rule)[0]}


def expected(spec,arm):
    m,r,v=arm
    job=task(m,1,spec['target'],RULE[r],spec['cal'][r])
    if v=='3':
        rows,_=design(job)
        job.update(target=[],calibration=dict(version=3,rule=RULE[r],plastic=True,rows=rows))
    elif m=='D':
        job['calibration']['first_contact']=True
    job.update(binary=BIN,node=spec['nodes'][arm],limit=1500,export=True)
    return job


def guard(spec,hidden,excluded,targets):
    center=fixed(spec['target'])
    require(all(dist(center,x)>20 for x in targets),'old neighbourhood')
    fitted=set()
    for arm in ARMS:
        rows,_=design(expected(spec,arm))
        r=arm[1]
        require([fixed(x['ticks']) for x in rows if x['role']=='train']==
            [t for t,y in labelled_controls(center,RULE[r])[0]],'different training')
        require([x['label'] for x in rows if x['role']=='calibration']==
             ([NO] if r=='E' else [NO,YES]),'calibration roles')
        fitted.update(fixed(x['ticks']) for x in rows)
    require(fitted.isdisjoint(excluded),'prior fitting input')
    require(spec['cal']['E']==spec['cal']['T'][:1] and len(fitted)==len(controls(center))+2,
            'unexpected fitted data')
    withheld=set()
    intervals={packet(t).identities(historical=True)[0] for t in excluded|fitted}
    for key,count,lo,hi in [('near',16,2,10),('boundary',16,30,40),('remote',16,41,500),('positive',9,1,10)]:
        require(len(hidden[key])==count,'panel size')
        for x in hidden[key]:
            q=identity(x)
            require(q not in fitted and q not in excluded and q not in withheld,'control leak')
            q=fixed(x)
            require(lo<=dist(q,center)<=hi,'incorrect stratum')
            # Compare interval strings, absolute onsets, and translated onsets.
            raw,ticks,relative=packet(q).identities()
            require(identity(relative)==ticks and raw not in intervals,'interval mismatch')
            intervals.add(raw)
            withheld.add(q)
    return fitted|withheld


def draw(folder,seed):
    forbidden,centers=historical(folder)
    rng=random.Random(seed)
    universe=[(20,x,y,520) for x in range(60,441) for y in range(x+40,481)]
    require(len(universe)==72771,'domain')
    registry=[]
    for i in range(SLOTS):
        for attempt in range(10000):
            t=rng.choice(universe)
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
        spec=dict(name=f'L{i+1:02}',target=list(t),cal=dict(E=[list(q[0])],T=[list(q[0]),list(p[0])]),
                  nodes=dict(zip(order,NODES)),order=order,draw=attempt+1)
        hidden=dict(near=list(map(list,p[1:17])),boundary=list(map(list,rng.sample(strata[1],16))),
                    remote=list(map(list,q[1:])),positive=list(map(list,p[17:])),seed=rng.getrandbits(31))
        forbidden.update(guard(spec,hidden,forbidden,centers))
        centers.add(t)
        registry.append([spec,hidden])
    return registry


def panel(hidden,rule):
    return (hidden['near'] if rule=='E' else hidden['boundary'])+hidden['remote']+(
            [] if rule=='E' else hidden['positive'])


def drill(folder):
    records=draw(folder,17)
    f,t=historical(folder)
    spec,h=records[0]
    for x in (spec['target'],spec['cal']['T'][1],list(next(q for q in sorted(controls(spec['target']))
            if dist(q,spec['target'])==30)),[v+17 for v in spec['target']]):
        bad=copy.deepcopy(h)
        bad['positive'][-1]=x
        try:
            guard(spec,bad,f,t)
        except ValueError as ex:
            if str(ex)=='control leak':
                continue
            raise
        raise RuntimeError('leak not detected')
    print('dry allocation verified, rejected 4 planted leaks')


def seal(folder):
    seed=os.urandom(32).hex()
    series=draw(folder,seed)
    box=folder/'sealed'
    box.mkdir(mode=0o700)
    write(box/'seed.json',seed)
    for node in set(NODES):
        dest=folder/f'fit{node}'
        dest.mkdir()
        write(dest/'tasks.json',[[spec,a] for spec,_ in series for a in spec['order'] if spec['nodes'][a]==node])
    for spec,h in series:
        write(box/(spec['name']+'.json'),[spec,h])
        for a in ARMS:
            write(box/(spec['name']+a+'.closed'),dict(inputs=panel(h,a[1]),seed=h['seed']))
    lock=dict(root=VERSION,pulse=PULSE,binary=BIN,allocator=sha(Path(__file__)),tasks=SLOTS,arms=ARMS,
              files={p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()})
    write(folder/'lock.json',lock)
    verify(folder)


def verify(folder):
    lock=read(folder/'lock.json')
    require(lock['root']==VERSION and lock['pulse']==PULSE and lock['binary']==BIN and
            lock['allocator']==sha(Path(__file__)) and lock['arms']==ARMS and lock['tasks']==SLOTS and
            all(sha(folder/f)==v for f,v in lock['files'].items()),'changed registration')
    box=folder/'sealed'
    series=draw(folder,read(box/'seed.json'))
    for spec,h in series:
        require(read(box/(spec['name']+'.json'))==[spec,h],'panel reconstruction')
        for arm in ARMS:
            require(read(box/(spec['name']+arm+'.closed'))==dict(inputs=panel(h,arm[1]),seed=h['seed']),
                    'wrong test copy')
    for n in set(NODES):
        require(read(folder/f'fit{n}/tasks.json')==[[s,a] for s,_ in series for a in s['order']
                if s['nodes'][a]==n],'training dispatch')
    print('committed',sha(folder/'lock.json'),SLOTS,'targets',len(ARMS)*SLOTS,'assignments')
    return series


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['drill','seal','verify'])
    p.add_argument('folder',type=Path)
    args=p.parse_args()
    globals()[args.action](args.folder)
