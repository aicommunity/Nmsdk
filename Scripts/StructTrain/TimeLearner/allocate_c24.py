"""C24. One previously unobserved four-pulse target. No parameter selection by test outcome."""
import os
import subprocess
import time
from pathlib import Path
from . import allocate_c23, guard_c20
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

BINARY='867d70539d326aa27a602d8bc4de5bd639da89dbe31ff720b77f55434ae744a7'
PARENT='78c81d7f30e77a57b176c96fa0c5657db066e63a4f73d8edd27832408841d8ff'
PRIOR_TEST='25f7b31c6a1d03e010413680ddccfded0f89ad442e17db2454127753b58feef1'
PRIMARY=('D-S','D-RC','D-full','D-first','A-S','A-RC','A-full','A-route')
SECONDARY={'D-restore':'D-first','A-joint':'A-route'}
NODES={'D-first':11,'A-route':4}
RULES=('One D-first attempt. Select structural if the training gap exceeds 8e-10. '
       'Otherwise use the existing D-restore fit before calibration. No retries. '
       'Run D-restore separately only when D-first keeps a structural fit. '
       'Run A-joint separately only for a stem collision and changed admission versus A-S. '
       'No duplicate run for an identical training proposal. No imputed test results.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C23','C24 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C24',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D349a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['scientific_question']='Does selection on the training panel preserve recognition on new data?'
    d['calibration_control']='After scoring, remove just the training lower bound from the threshold calculation. Verify initial crossings on raw signals. Count extra false responses by group. No retraining, no change to admissions.'
    d['prediction']='At least one additional near false response per admitted D-first and A-route using only 16 calibration foils, no new distant response. Separate evaluation on each method.'
    d['stop']='One new target. Compare admissions, all decisions, margins, latencies, CPU, edit counts and actual parameters. No retuning.'
    d['methods_source']='ShortPacket.ru.md, D349 and A287. Frozen after C23 and two repeats. No new parameter range.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C24' and reg['binary']==BINARY and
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


def choose(trial,extended):
    lo,hi,_=map(float,trial['training'].split())
    rule=trial['rule']
    first=dict(training=trial['training'],edits=int(rule[11])+int(rule[6]))
    structural=hi-lo>8.e-10
    return dict(trial if structural else extended,first=first,stage=9 if structural else 8)


def forecast(folder,tools):
    result=allocate_c23.forecast(folder,tools)
    trial=result.pop('D-split')
    result['D-first']=choose(trial,result['D-restore'])
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    actual=list(PRIMARY)
    other={}
    candidate=pred['D-first']
    lo,hi,_=map(float,candidate['first']['training'].split())
    if hi-lo>8.e-10:
        require(candidate['stage']==9 and candidate['training']==candidate['first']['training'],
                'wrong structural stage')
        actual.append('D-restore')
    else:
        require(candidate==dict(pred['D-restore'],first=candidate['first'],stage=8),'wrong fallback')
        other['D-restore']='same fitted proposal as D-first, no separate run'
    if pred['A-route']['collision'].startswith('0 '):
        require(all(pred['A-joint'].get(k)==pred['A-route'].get(k)
                    for k in ('training','settings','accepted','refused')),'different structural fit')
        other['A-joint']='same physical paths as A-route'
    elif ('accepted' in pred['A-joint'])!=('accepted' in pred['A-S']):
        actual.append('A-joint')
    else:other['A-joint']='equations only'
    return actual,other


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
