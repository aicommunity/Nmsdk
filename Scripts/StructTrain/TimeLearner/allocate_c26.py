"""C26. One previously unobserved four-pulse target. No parameter selection by test outcome."""
import os
import subprocess
import time
from pathlib import Path
from . import allocate_c25, guard_c20
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

BINARY='1557a4583307865c6b81ceca34f31a1c0cdf387393c43cf021540cbde69f206f'
PARENT='217b255bdf1ebcaa6c0edd5e2558ec4dd3db5ea3d31d116254109aca322f90bf'
PRIOR_TEST='d203cf1ba4242feaba996d00dbe71c62638dff6cc36722993ddc2a0db856ddf4'
PRIMARY=('D-S','D-RC','D-full','D-scale','A-S','A-RC','A-full','A-coupled')
SECONDARY={'D-first':'D-S/D-full','A-route':'A-coupled'}
NODES={'D-scale':11,'A-coupled':4}
RULES=('One native fit per primary variant. Previously fixed calibrations and bounds. '
       'Run D-first only on a successful contact transfer or distinct availability vs D-full. '
       'Run A-route for stem collisions or different physical path proposals. '
       'Use only training evidence for these choices. Never impute unobserved decisions.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C25','C26 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C26',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed A295a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['scientific_question']='Do the two-scale branch and the coupled structural paths recognise a new target? Distinguish changed and unchanged solutions.'
    d['calibration_control']='After scoring, remove just the training lower bound from the threshold calculation. Verify initial crossings on raw signals. Count extra false responses by group. No retraining, no change to admissions.'
    d['prediction']='At least one additional near false response per admitted D-scale and A-coupled using only 16 calibration foils, no new distant response. Separate evaluation on each method.'
    d['stop']='One new target. Compare admissions, all decisions, margins, latencies, CPU, edit counts and actual parameters. No retuning.'
    d['methods_source']='ShortPacket.ru.md, D363 and A296. Frozen after C25 and C25R. No new parameter range.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C26' and reg['binary']==BINARY and
            not reg['known_target'] and reg['previous_design']==PARENT and h==tuple(prior) and
            reg['history']==digest([q.identities(historical=True) for q in prior]) and
            reg['comparisons']==list(PRIMARY)+list(SECONDARY) and reg['distant_from']==centers and
            reg['primary']==list(PRIMARY) and reg['secondary']==SECONDARY and
            reg['conditional']==RULES,'wrong protocol')
    for f,expected in reg['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==expected,'changed reader '+f)
    check_contrasts(d)
    require(len(set(d.calibration+d.test))==49 and set(h).isdisjoint(d.calibration+d.test)
            and set(training_controls(d.target.ticks)+early_probes(d.target.ticks)+middle_controls(d.target.ticks))
                    .isdisjoint(d.calibration+d.test),'overlap')
    distance=min(max(abs(x-y) for x,y in zip(p,d.target.ticks)) for p in centers)
    require(distance>20,'old neighbourhood')
    return distance


def forecast(folder,tools):
    result=allocate_c25.forecast(folder,tools)
    result.pop('D-restore')
    result.pop('A-joint')
    _,d,_=sealed(folder)
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    p=subprocess.run([tools/'check_c17r_fit','A-coupled'],input=text,text=True,
                     capture_output=True,timeout=240)
    require(p.returncode in (0,2),'coupled forecast')
    result['A-coupled']=dict(line.split(' ',1) for line in p.stdout.splitlines())
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    actual=list(PRIMARY)
    other={}
    candidate=pred['D-first']
    def can_train(ref):
        if 'training' not in ref:return False
        lo,hi,_=map(float,ref['training'].split())
        return hi-lo>8.e-10
    if candidate['stage']==9:
        if 'position' in candidate:actual.append('D-first')
        else:
            require(candidate['settings']==pred['D-S']['settings'],'unexpected D-S change')
            other['D-first']='unchanged structural fit'
    elif can_train(candidate)!=can_train(pred['D-full']):actual.append('D-first')
    else:other['D-first']='same training availability as D-full, not tested'
    route=pred['A-route']
    if not route['collision'].startswith('0 ') or route.get('settings')!=pred['A-coupled'].get('settings'):
        actual.append('A-route')
    else:
        require(route['training']==pred['A-coupled']['training'],'different physical forecast')
        other['A-route']='same physical proposal as A-coupled, not tested'
    return actual,other


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
