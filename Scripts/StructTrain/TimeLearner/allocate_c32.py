"""C32. Freeze one C13 design before any fit. Preserve the C13 contrast counts."""
import os
from pathlib import Path
import time
from .common_temporal_comparison import packet
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed

from . import allocate_c31,guard_c20
from .packet_family_study import setup
from .policy430 import BINARY

PRIMARY=('D-S','D-RC','D-full','D-policy','A-S','A-RC','A-full','A-policy')
SECONDARY={m:'training forecast only' for m in ('D-displaced','D-staged','A-coupled','A-route')}
NODES={'D-S':11,'D-RC':17,'D-full':17,'D-policy':11,'A-policy':4}

PARENT='b52d51fd3776aefcdfe98752bcbaa386156d28bea1580cacd55250c2ce7275bf'
PRIOR_TEST='91e20b80c945896c7debfba7cbd858431b08a7a799d15d353c45b00e785244a9'
RULES=('One C13 assignment without conditioning on a middle pair. No model-based filtering. '
       'Compare six original methods and both mode 19 learners. Fixed groups before RC. '
       'Change the axon stem only if target and control share rising edges during training. '
       'Never change rules on calibration or recognition.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C31','C32 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    shift=read(parent.parent/'D428/shift/declaration.json')['cases']
    for case,z in [('early',(20,368,408,520)),('wide',(20,368,410,520))]:
        require(shift[case]['ticks']==list(z) and shift[case]['design']==PARENT and
                packet(z) not in banned,'unaccounted supplemental exposure')
        banned.append(packet(z))
    require(len(banned)==4662,'unexpected input history')
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C32',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D430a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,require_middle=False,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['budget_seconds']['guard']=600
    d['scientific_question']='Does the training-only choice in mode 19 preserve admission and recognition at reduced parameter cost?'
    d['prediction']='D-policy and A-policy: one target response and zero false positives if admitted. Record failures separately. Test the realised branch only.'
    d['support']='C13 contrasts; reserve possible middle pairs without requiring one.'
    d['auxiliary']='Optional middle pair, outside the 32. Admitted dendritic fits and A-policy. Label training exposure separately.'
    d['stop']='One assignment. One fit per arm. No replacement. 16 calibration, 32 test negatives plus target and cold reload.'
    d['methods_source']='ShortPacket.ru.md, D393-D395 and A319-A322. Modes 13 and 18, policies D430 and A357.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C32' and reg['binary']==BINARY and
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

def decision(fixed,staged):
    """Stop after the first separation, irrespective of calibration status."""
    if fixed.get('refused') not in ('training gap','packet_fixed_geometry'):
        return dict(fixed,policy_source=18)
    trial=fixed['first']
    low,high,_=map(float,trial['training'].split())
    if high-low>8.e-10:
        require(fixed.get('refused')=='packet_fixed_geometry','inconsistent separation')
        return dict(fixed,policy_source=18)
    failed=fixed.get('selected',9)
    edits=trial['edits']
    if failed==14:edits=1+fixed['layout'][3]
    elif failed==16:edits=fixed['layout'][4]+4
    elif failed==18:edits=sum(min(4,abs(v)) for v in fixed['placement'][2:])
    else:require(failed==9,'structural mode')
    outcome=dict(training=fixed.get('training',trial['training']),edits=edits)
    x,y,_=map(float,outcome['training'].split())
    require(y-x<=8.e-10 and staged['selected'] in (0,12)
            and allocate_c31.same_trial(staged['first'],trial),'earlier training accepted')
    return dict(staged,policy_source=13,failed=failed,initial=trial,first=outcome)


def forecast(folder,tools):
    result=allocate_c31.forecast(folder,tools)
    result['D-policy']=decision(result['D-displaced'],result['D-staged'])
    collision=result['A-route']['prior_collision']
    result['A-policy']=dict(result['A-route' if collision else 'A-coupled'],
                            policy_source=7 if collision else 8)
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    require(pred['D-policy']==decision(pred['D-displaced'],pred['D-staged']),'branch policy')
    collision=pred['A-route']['prior_collision']
    require(pred['A-policy']==dict(pred['A-route' if collision else 'A-coupled'],
                                   policy_source=7 if collision else 8),'stem policy')
    return list(PRIMARY),dict(SECONDARY)


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
