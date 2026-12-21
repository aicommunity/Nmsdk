"""C34. Freeze one C13 design before any fit. Preserve the C13 contrast counts."""
import os
from pathlib import Path
import time
from .common_temporal_comparison import packet
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed

from . import allocate_c33,guard_c20
from .packet_family_study import setup
import subprocess

BINARY='ae6a848c7c3b03a2a122fb9f77730aeb81a32507bf1306f592b61bf296df8f62'
PRIMARY=(*allocate_c33.PRIMARY,'D-eighths')
SECONDARY=allocate_c33.SECONDARY
NODES=dict(allocate_c33.NODES,**{'D-eighths':17})
PARENT='69737cf59dac5c8a5061d2d0edc6cab45002f482ddecaa302c465340f3ba51cd'
PRIOR_TEST='d7cb5318b63f8395ab8a113108257e9fe73ab445fff60d83aa90ff212d104643'
RULES=('One C13 assignment conditioned only on inner spacing at most 60 ticks. '
       'C13 contrast support requires at least 42 ticks. No model-based filtering. '
       'Compare six original methods, both mode 19 learners, D-capacity and D-eighths. '
       'No tuning on calibration or recognition. Keep separate from unrestricted tasks.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C33','C34 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    require(len(banned)==4776,'unexpected input history')
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C34',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D444b release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,require_middle=False,close_pair=True,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['budget_seconds']['guard']=600
    d['scientific_question']='Can mode 21 recognize a new close pair by movement of identical synapses? Does the basal axonal model require any parameter adjustment?'
    d['prediction']='D-eighths: expect one target response and no false positives if admitted. Narrower upward tolerance than D-capacity. Expect no advantage of A-RC over A-S when both are admitted. Check for transformed duplicates.'
    d['support']='C13 contrasts and inner spacing 42..60; reserve possible middle pairs.'
    d['auxiliary']='Optional middle pair, outside the 32. Admitted dendritic fits and A-policy. Label training exposure separately.'
    d['stop']='One assignment. One fit per arm. No replacement. 16 calibration, 32 test negatives plus target and cold reload.'
    d['methods_source']='ShortPacket.ru.md, D393-D395 and A319-A322. Modes 13 and 18, policies D430 and A357, close-pair fit D437 and structural close-pair fit D444.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C34' and reg['binary']==BINARY and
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


def eighths(log):
    v=dict(line.split(' ',1) for line in log.splitlines())
    if 'refused' in v:return dict(refused=v['refused'])
    q=dict(training=v['training'],placement=list(map(int,v['placement'].split())),
           estimates=list(map(float,v['estimates'].split())),
           steps=int(v['steps']),initial=float(v['initial']))
    if 'accepted' in v:q['accepted']=v['accepted']
    elif 'calibration' not in v:q['refused']='training gap'
    else:q['calibration']=v['calibration']
    return q


def forecast(folder,tools):
    result=allocate_c33.forecast(folder,tools)
    _,d,_=sealed(folder)
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    require(len(d.calibration)==17 and d.calibration[0]==d.target,'calibration order')
    log=subprocess.check_output([tools/'forecast_eighths'],input=text,text=True,timeout=240)
    result['D-eighths']=eighths(log)
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    allocate_c33.selection({m:q for m,q in pred.items() if m!='D-eighths'})
    return list(PRIMARY),dict(SECONDARY)


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
