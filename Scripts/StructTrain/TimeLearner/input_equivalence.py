"""Audit already assigned stimuli after transformation at the shared axon."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import time
from .common_temporal_comparison import packet, measure
from .common_temporal_allocation import training_controls
from .packet_family_study import require, observation, read, write, sealed, sha, digest, properties
from .guard_c17r import check_usage
from .packet_stem_pairs import decode
from .first_attempts import NAMES

NODES={'A-coupled':4,'D-displaced':11}
TRAIN=[20,94,389,520]
CONTROL=[20,95,389,520]


def declare(root):
    c,d,_=sealed(root.parent/'C31')
    require(packet(tuple(TRAIN)) in training_controls(d.target.ticks)
            and packet(tuple(CONTROL)) in d.test,'C31 pair')
    write(root/'declaration.json',dict(design=c['design'],apps=NODES,training=TRAIN,test=CONTROL,
          protocol=sha(root/'protocol431.txt'),reader=sha(Path(__file__)),time=time.time()))


def job(root,m):
    r=root.parent/'C31'/m
    x=read(r/'training.json')
    q=read(r/'result.json')
    p=read(r/(m+'-cold.json'))
    require(q['cold_equal'] and q['complete'] and q['admission']==digest(x['proof'])
            and not p['train'] and p['model']==x['model'],'changed model')
    return dict(p,node=NODES[m],phase='guard',start=0,limit=600,inputs=[TRAIN])


def issue(root,tag,m):
    require(tag=='pair','test ID')
    p=root/'shift'/tag/m
    p.mkdir(parents=True)
    write(p/(m+'-guard.json'),job(root,m))


def one(path,x,graph):
    f=path.with_suffix('.json')
    index=read(f)['inputs'].index(x)
    rows,_,_,g=observation(path,f)
    require(g==graph,'changed graph')
    z=rows[index]
    v=measure(z,packet(tuple(x)),g,z.threshold)
    transitions=None
    if path.name.startswith('A-'):
        transitions=json.loads(properties(path)['PacketEvidence'])['stem_trains'][index]
    return z,dict(transitions=transitions,spikes=v['spikes'],peak=max(v['before'],v['after']))


def pair(root,m):
    d=read(root/'declaration.json')
    base=root.parent/'C31'/m
    a=read(base/'training.json')
    if a['error']:
        require(not (root/'shift/pair'/m).exists(),'denied')
        return dict(error=a['error'])
    old,=[f for f in base.glob(m+'-part*.json') if CONTROL in read(f)['inputs']]
    current=root/'shift/pair'/m/(m+'-guard')
    cost=check_usage(current,job(root,m))
    latest=max(t['start']+t['wall'] for t in read(base/'result.json')['costs'])
    require(cost['start']>=max(d['time'],latest)-10,'before score')
    x,r=one(current,TRAIN,a['proof']['graph'])
    y,s=one(old.with_suffix(''),CONTROL,a['proof']['graph'])
    require(x.source!=y.source and x.threshold==y.threshold,'inputs')
    out=dict(training=r,test=s,equal_potential=x.potential==y.potential,
             equal_output=x.output==y.output,samples=len(x.potential),cpu=cost['cpu'])
    if m.startswith('A'):
        out['equal_starts']=decode(r['transitions'])==decode(s['transitions'])
    return out


def collisions(controls,train,cal,t):
    count=Counter(controls)
    novel=set(count)-set(train)-set(cal)-{t}
    return dict(against_target=controls.count(t),against_train=sum(q in train for q in controls),
                against_cal=sum(q in cal for q in controls),distinct=len(count),new=len(novel),
                repeated_within=len(controls)-len(count),new_presentations=sum(q in novel for q in controls))


def task(folder,tmp):
    m='A-S'
    f=folder/m
    fit=read(f/'training.json')
    if fit['error']:
        require(not (f/'result.json').exists(),'failed model')
        return dict(error=fit['error'])
    c,d,_=sealed(folder)
    model=json.loads(fit['model'])
    r=read(f/'result.json')
    require(r['protocol']==c['design'] and r['complete'] and r['cold_equal']
            and r['admission']==digest(fit['proof']),'wrong model')
    q=model['request']
    params=q['unit_links']+[q['gain'],q['turn_on'],model['threshold']]
    require(q['synapse_ohms']==[86000000]*4,'adaptation')
    rows=r['classified']
    require([tuple(z['ticks']) for z in rows]==[x.ticks for x in d.test],'panel')
    target=d.target.ticks
    train=[x.ticks for x in training_controls(target)]
    cal=[x.ticks for x in d.calibration if x.ticks!=target]
    test=[tuple(z['ticks']) for z in rows if z['kind']!='target']
    panel=[target]+train+cal+test
    require(len(train)==7 and len(cal)==16 and len(test)==32 and len(set(panel))==56,'overlap')
    raw=''.join(' '.join(map(str,row))+'\n' for row in [params,*panel])
    res=subprocess.check_output([tmp/'replay_c18_axon'],text=True,input=raw,timeout=240)
    first,starts,ends,peaks={},{},{},{}
    for ticks,s in zip(panel,res.splitlines(),strict=True):
        i,v,*t=s.split()
        first[ticks]=int(i)
        peaks[ticks]=float(v)
        starts[ticks]=tuple(map(int,t[:4]))
        ends[ticks]=tuple(map(int,t[4:]))
    for z in rows:
        t=tuple(z['ticks'])
        require(first[t]==(z['spikes'] or [-1])[0],'first crossing')
        if not z['spikes']:require(abs(z['peak']-peaks[t])<1e-10,'silent maximum')
    require(abs(peaks[target]-model['late_max'])<1e-10,'target')
    def key(ticks):
        # The direct recurrence is injective for these nonoverlapping pulses.
        require(all(y-x>=20 for x,y in zip(ticks,ticks[1:])),'duration')
        v=0.
        values=[]
        active={i for j in ticks for i in range(j,j+20)}
        for j in range(541):
            v+=(float(j in active)-v)/20.
            values.append(v)
        return tuple(values)
    def count(fn):
        return collisions(list(map(fn,test)),list(map(fn,train)),list(map(fn,cal)),fn(target))
    overlaps=[]
    for i,t in enumerate(test):
        for other in panel[:24+i]:
            if starts[t]!=starts[other]:continue
            require(first[t]==first[other] and peaks[t]==peaks[other],'synaptic response')
            overlaps.append(dict(ticks=t,other=other,rises=starts[t],falls=[ends[t],ends[other]],
                                 peak=peaks[t],first=first[t]))
    return dict(axon=count(starts.get),direct=count(key),overlap=overlaps,
                dendrite=not bool(read(folder/'D-RC/training.json')['error']),source=sha(f/'result.json'))


def verify(root,tmp):
    d=read(root/'declaration.json')
    require(d['reader']==sha(Path(__file__)) and d['protocol']==sha(root/'protocol431.txt')
            and d['apps']==NODES and d['training']==TRAIN and d['test']==CONTROL
            and d['design']==sealed(root.parent/'C31')[0]['design'],'protocol')
    records={k:task(root.parent/('S25/S25-N' if k=='S25-N' else k),tmp) for k in NAMES}
    return dict(pair={m:pair(root,m) for m in NODES},tasks=records)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
