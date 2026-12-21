"""C33. Freeze one C13 design before any fit. Preserve the C13 contrast counts."""
import os
from pathlib import Path
import time
from .common_temporal_comparison import packet
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed

from . import allocate_c32,guard_c20
from .packet_family_study import setup
import subprocess

BINARY='a42c295667880be36de4d6fafbafe5175cc0485c67edfac4ab95f04ee245feb1'
PRIMARY=(*allocate_c32.PRIMARY,'D-capacity')
SECONDARY=allocate_c32.SECONDARY
NODES=dict(allocate_c32.NODES,**{'D-capacity':11})
PARENT='6d1c35884451b60a4eb2b728eea37ff68e63b8749e83b12ee020523917bd800a'
PRIOR_TEST='aea05149c3baffae47e5912b033ba2332095ff3b89e0cbbd0349b546b900600b'
RULES=('One C13 assignment conditioned only on inner spacing at most 60 ticks. '
       'C13 contrast support requires at least 42 ticks. No model-based filtering. '
       'Compare six original methods, both mode 19 learners and D-capacity. '
       'No tuning on calibration or recognition. Keep separate from unrestricted tasks.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C32','C33 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    more=read(parent.parent/'D438/plan.json')
    require(more['design']==PARENT and len(more['inputs'])==4 and len(banned)==4717,'history')
    for ticks in more['inputs']:
        p=packet(tuple(ticks))
        require(p not in banned,'unaccounted supplemental exposure')
        banned.append(p)
    require(len(banned)==4721,'unexpected input history')
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C33',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D437a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,require_middle=False,close_pair=True,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['budget_seconds']['guard']=600
    d['scientific_question']='Can mode 20 recognize a new close pair with both resistances fixed? Does the axonal stem preserve its distinct onsets?'
    d['prediction']='D-capacity, D-policy and A-policy: one target response and zero false positives if admitted. Record failures separately. When admitted together expect lower D-capacity upward tolerance vs D-policy and higher latency of A-policy.'
    d['support']='C13 contrasts and inner spacing 42..60; reserve possible middle pairs.'
    d['auxiliary']='Optional middle pair, outside the 32. Admitted dendritic fits and A-policy. Label training exposure separately.'
    d['stop']='One assignment. One fit per arm. No replacement. 16 calibration, 32 test negatives plus target and cold reload.'
    d['methods_source']='ShortPacket.ru.md, D393-D395 and A319-A322. Modes 13 and 18, policies D430 and A357, close-pair fit D437.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C33' and reg['binary']==BINARY and
            not reg['known_target'] and reg['previous_design']==PARENT and h==tuple(prior) and
            reg['history']==digest([q.identities(historical=True) for q in prior]) and
            reg['comparisons']==list(PRIMARY)+list(SECONDARY) and reg['distant_from']==centers and
            reg['primary']==list(PRIMARY) and reg['secondary']==SECONDARY and
            reg['conditional']==RULES and reg['close_pair'] is True and 42<=d.target.ticks[2]-d.target.ticks[1]<=60 and reg['require_middle'] is False and reg['reserve_middle'] is True,'wrong protocol')
    for f,expected in reg['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==expected,'changed reader '+f)
    check_contrasts(d)
    extra=middle_controls(d.target.ticks)
    require(not set(extra).intersection(h),'middle pair')
    require(len(set(d.calibration+d.test))==49 and set(h).isdisjoint(d.calibration+d.test)
            and set(training_controls(d.target.ticks)+early_probes(d.target.ticks)+extra)
                    .isdisjoint(d.calibration+d.test),'overlap')
    distance=min(max(abs(x-y) for x,y in zip(p,d.target.ticks)) for p in centers)
    require(distance>20,'old neighbourhood')
    return distance


def capacity(log):
    lines=log.splitlines()
    values=dict(line.split(' ',1) for line in lines)
    if 'refused' in values:return dict(refused=values['refused'])
    _,_,site,end=values['geometry'].split()
    steps,mid,tip,_,_=values['iteration'].split()
    require(0<=int(steps)<12 and int(site)<int(end),'capacity fit')
    q=dict(training=values['training'],initial=float(values['nominal']),steps=int(steps),
           settings=f'1 {site} {end} 0 1 86000000 86000000 {mid} {tip}')
    if 'accepted' in values:q['accepted']=values['accepted']
    elif 'calibration' not in values:q['refused']='training gap'
    else:q['calibration']=values['calibration']
    return q


def forecast(folder,tools):
    result=allocate_c32.forecast(folder,tools)
    _,d,_=sealed(folder)
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    require(len(d.calibration)==17 and d.calibration[0]==d.target,'calibration order')
    log=subprocess.check_output([tools/'close_capacity','forecast'],input=text,text=True,timeout=240)
    result['D-capacity']=capacity(log)
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    allocate_c32.selection({m:q for m,q in pred.items() if m!='D-capacity'})
    return list(PRIMARY),dict(SECONDARY)


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
