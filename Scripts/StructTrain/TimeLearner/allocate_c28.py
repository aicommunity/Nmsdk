"""C28. Freeze a single conditional design before any fit. Preserve the C13 contrast counts."""
import os
from pathlib import Path
import subprocess
import time
from . import allocate_c22, guard_c20
from .common_temporal_comparison import packet
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

BINARY='5ed3d41a79303edfc83221af115aef1cd48c7e77daba76fb183b83df6de6d926'
PARENT='c83e8198c3b92ec23cd856cb2ec29ac026407cf2c0854f855dac5cbf4fc04e04'
PRIOR_TEST='d534fd71bbf0531954240f56696ea92b15dc75c23d1ed80938c4975f3c54ebb6'
PRIMARY=('D-S','D-RC','D-full','D-staged','A-S','A-RC','A-full','A-coupled')
SECONDARY={'A-route':'A-coupled'}
NODES={'D-S':11,'D-RC':17,'D-full':17,'D-staged':11,'A-coupled':4}
RULES=('One draw conditional solely on input geometry. No model-based filtering. '
       'Split contacts first, then D-full on failed separation only, and D-direct only after '
       '14 unsuccessful projection steps. Never switch after calibration. '
       'A-coupled with nominal stem. Add A-route only for training onset collision.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C27','C28 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    past=read(parent.parent/'C16R2/shift/declaration.json')['cases']
    for task,ticks in [('C16R',(20,224,264,520)),('C26',(20,193,233,520))]:
        require(past[task]['ticks']==list(ticks) and packet(ticks) not in banned,'changed shift')
        banned.append(packet(ticks))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C28',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D395a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,require_middle=True,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['budget_seconds']['guard']=600
    d['scientific_question']='Does the fixed training-only decision retain separability on a new middle-pair assignment?'
    d['prediction']='D-staged and A-coupled: one target response and zero false positives if admitted. Record failures separately. Test the realised branch only.'
    d['support']='Original C13 contrast support restricted to targets with one distinct, previously unused middle pair. Report separately.'
    d['auxiliary']='Middle pair, outside the 32. Admitted dendritic fits and A-coupled. Label training exposure separately.'
    d['stop']='One assignment. One fit per arm. No replacement. 16 calibration, 32 test negatives plus target and cold reload.'
    d['methods_source']='ShortPacket.ru.md, D393-D395 and A319-A322. Optional mode 13. A-coupled unchanged.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C28' and reg['binary']==BINARY and
            not reg['known_target'] and reg['previous_design']==PARENT and h==tuple(prior) and
            reg['history']==digest([q.identities(historical=True) for q in prior]) and
            reg['comparisons']==list(PRIMARY)+list(SECONDARY) and reg['distant_from']==centers and
            reg['primary']==list(PRIMARY) and reg['secondary']==SECONDARY and
            reg['conditional']==RULES and reg['require_middle'] is True,'wrong protocol')
    for f,expected in reg['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==expected,'changed reader '+f)
    check_contrasts(d)
    extra=middle_controls(d.target.ticks)
    require(len(extra)==1 and extra[0] not in h,'middle pair')
    require(len(set(d.calibration+d.test))==49 and set(h).isdisjoint(d.calibration+d.test)
            and set(training_controls(d.target.ticks)+early_probes(d.target.ticks)+extra)
                    .isdisjoint(d.calibration+d.test),'overlap')
    distance=min(max(abs(x-y) for x,y in zip(p,d.target.ticks)) for p in centers)
    require(distance>20,'old neighbourhood')
    return distance


def forecast(folder,tools):
    d=sealed(folder)[1]
    result=allocate_c22.forecast(folder,tools,requested=PRIMARY)
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    raw=text.splitlines()[0]+'\n'
    def predict(tool,*args):
        p=subprocess.run([tools/tool,*args],input=text,text=True,capture_output=True,timeout=240)
        require(p.returncode in (0,2),'forecast error '+tool)
        return dict(line.split(' ',1) for line in p.stdout.splitlines())
    fields=subprocess.check_output([tools/'bounds_d342'],input=raw,text=True,timeout=240).split()
    require(len(fields)==16 and list(map(int,fields[:2]))==list(d.target.ticks[1:3]),'contact rule')
    split=int(fields[6])
    first=predict('split_contacts','train') if split else result['D-S']
    lo,hi,_=map(float,first['training'].split())
    require(abs(hi-lo-float(fields[7]))<1e-12,'split gap')
    initial=dict(training=first['training'],edits=int(fields[11])+split)
    if hi-lo>8.e-10:
        proposal=dict(first,selected=9,steps=0)
    else:
        original=predict('check_projection')
        count=int(original.pop('steps'))
        require(original.get('refused')==result['D-full'].get('refused')
                and original.get('training')==result['D-full'].get('training'),'projection')
        if count==14 and original.get('refused')=='branch projection budget' and middle_controls(d.target.ticks):
            proposal=dict(predict('check_direct','D-direct'),selected=12,steps=14)
        else:
            proposal=dict(original,selected=0,steps=count)
    result['D-staged']=dict(proposal,first=initial)
    result['A-coupled']=predict('check_c17r_fit','A-coupled')
    collision=predict('check_projection','collision')['collision']
    if int(collision):
        route=predict('check_c21_fit','A-route')
        require(int(route.get('collision',collision).split()[0])==int(collision),'stem collision')
        result['A-route']=dict(route,prior_collision=int(collision))
    else:
        result['A-route']=dict(prior_collision=0)
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    if pred['A-route']['prior_collision']:
        return [*PRIMARY,'A-route'],{}
    return list(PRIMARY),{'A-route':'no collision. No alternate stem fit.'}


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
