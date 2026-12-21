"""C31. Freeze one C13 design before any fit. Preserve the C13 contrast counts."""
import os
from pathlib import Path
import time
from .common_temporal_comparison import packet
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed

from . import allocate_c28,guard_c20
from .displaced_forecast import predict
from .packet_family_study import setup
from .compat_displaced import BINARY

PRIMARY=(*allocate_c28.PRIMARY,'D-displaced')
SECONDARY=allocate_c28.SECONDARY
NODES={**allocate_c28.NODES,'D-displaced':4}

PARENT='ace87ce0ec23746c0cae53165d4cefcea8e22a84fc6de3deea9308015e5cb743'
PRIOR_TEST='d9f5052469e3be2058dff818ec26cf516c5d6b1bdf41148e46fa075217d28f11'
RULES=('One C13 draw without requiring a middle pair. No model-based filtering. '
       'Split contacts first, then D-full on failed separation only, and D-direct only after '
       '14 unsuccessful projection steps. Never switch after calibration. '
       'Fixed groups: 9, then 18 after a failed single shift or 14 on a joint failure, then 16 only on an empty interval. '
       'A-coupled with nominal stem. Add A-route only for training onset collision.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C30','C31 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C31',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D424a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,require_middle=False,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['budget_seconds']['guard']=600
    d['scientific_question']='Does tuning change admission and classification compared to fixed groups on an unrestricted assignment?'
    d['prediction']='D-displaced, D-staged and A-coupled: one target response and zero false positives if admitted. Record failures separately. Test the realised branch only.'
    d['support']='C13 contrasts; reserve possible middle pairs without requiring one.'
    d['auxiliary']='Optional middle pair, outside the 32. Admitted dendritic fits and A-coupled. Label training exposure separately.'
    d['stop']='One assignment. One fit per arm. No replacement. 16 calibration, 32 test negatives plus target and cold reload.'
    d['methods_source']='ShortPacket.ru.md, D393-D395 and A319-A322. Modes 13 and 18 (D423 and D424). A-coupled unchanged.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C31' and reg['binary']==BINARY and
            not reg['known_target'] and reg['previous_design']==PARENT and h==tuple(prior) and
            reg['history']==digest([q.identities(historical=True) for q in prior]) and
            reg['comparisons']==list(PRIMARY)+list(SECONDARY) and reg['distant_from']==centers and
            reg['primary']==list(PRIMARY) and reg['secondary']==SECONDARY and
            reg['conditional']==RULES and reg['require_middle'] is False and reg['reserve_middle'] is True,'wrong protocol')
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

def forecast(folder,tools):
    result=allocate_c28.forecast(folder,tools)
    d=sealed(folder)[1]
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    fixed=predict(tools,text)
    require(same_trial(fixed['first'],result['D-staged']['first']),
            'first structural proposal')
    result['D-displaced']=fixed
    return result


def same_trial(left,right):
    x,y=[list(map(float,t['training'].split())) for t in (left,right)]
    return (len(x)==len(y)==3 and x[2]==y[2] and left['edits']==right['edits']
            and all(abs(a-b)<1.e-12 for a,b in zip(x,y)))


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    old,excluded=allocate_c28.selection({m:q for m,q in pred.items() if m!='D-displaced'})
    return [*PRIMARY,*[m for m in old if m in SECONDARY]],excluded


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
