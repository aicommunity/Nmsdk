"""C25. One previously unobserved four-pulse target. No parameter selection by test outcome."""
import os
import subprocess
import time
from pathlib import Path
from . import allocate_c23, guard_c20
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

BINARY='4e5b4ca2068d070fbc60f9d5272d5a3cefdea47437141d40adaa4ea70b67e103'
PARENT='ccfa540595a0c9cf41b8eb99725a6ce3783163203064425b193fca1d7bc3b687'
PRIOR_TEST='9591f6795d81e2d72521767b1beed31387a761a364cdfd15b382eb2a0077d2d4'
PRIMARY=('D-S','D-RC','D-full','D-first','D-scale','A-S','A-RC','A-full','A-route')
SECONDARY={'D-restore':'D-first','A-joint':'A-route'}
NODES={'D-scale':11,'A-route':4}
RULES=('One D-scale attempt. Fixed D-S contacts and resistances. One correction within 2% and 4%. '
       'One D-first attempt. Select structural if the training gap exceeds 8e-10. '
       'Otherwise use the existing D-restore fit before calibration. No retries. '
       'Run D-restore separately only when D-first keeps a structural fit. '
       'Run A-joint separately only for a stem collision and changed admission versus A-S. '
       'No duplicate run for an identical training proposal. No imputed test results.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C24','C25 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C25',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D358b release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['scientific_question']='Do fixed contacts and two scales suffice on a new target? Compare with D-S, D-RC, D-full and A-route.'
    d['calibration_control']='After scoring, remove just the training lower bound from the threshold calculation. Verify initial crossings on raw signals. Count extra false responses by group. No retraining, no change to admissions.'
    d['prediction']='At least one additional near false response per admitted D-scale and A-route using only 16 calibration foils, no new distant response. Separate evaluation on each method.'
    d['stop']='One new target. Compare admissions, all decisions, margins, latencies, CPU, edit counts and actual parameters. No retuning.'
    d['methods_source']='ShortPacket.ru.md, D355, D358 and A292. Frozen after C24 and repeats. No new parameter range.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C25' and reg['binary']==BINARY and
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


def scale_reference(folder,tools,base):
    # Reconstruct the frozen D-S geometry, then use an independent finite
    # difference calculation. No observed test responses or test predictions.
    _,d,_=sealed(folder)
    t=d.target.ticks
    raw='case25 '+' '.join(map(str,t))+'\n'
    log=subprocess.check_output([tools/'bounds_d356'],input=raw,text=True,timeout=240)
    fit=dict(row.split(' ',1) if ' ' in row else (row,'') for row in log.splitlines())
    initial=base['training']
    low,high,_=map(float,initial.split())
    spec=base['settings'].split()
    if 'singular' in fit:
        return dict(base,structural=initial,trials=0,scale_result='singular')
    require(fit['nominal'].split()[:3]==spec[1:4] and spec[5:7]==['86000000']*2,'different sites')
    if high-low>8.e-10 or 'guarded' not in fit:
        return dict(base,structural=initial,trials=0,scale_result='retained')
    index,_,gap=fit['guarded'].split()
    if float(gap)<=8.e-10:
        return dict(base,structural=initial,trials=1,scale_result='rejected')
    x,y,_=map(float,fit['solution'].split())
    require(abs(x)<=.02 and abs(y)<=.04,'outside')
    spec[7:]=[str(1+x),str(1+y)]
    rows=[[1,.99,*spec[1:]],*[p.ticks for p in d.calibration],*([t]*16)]
    inp=''.join(' '.join(map(str,r))+'\n' for r in rows)
    captures=subprocess.check_output([tools/'packet_baselines','test'],input=inp,text=True,timeout=240)
    peaks=[float(a.split()[1]) for a in captures.splitlines()][:17]
    require(len(peaks)==17,'calibration')
    high=peaks[0]
    low=high-float(gap)
    lower=max(low,max(peaks[1:]))
    if lower>=high:
        return dict(training=f'{low} {high} {index}',structural=initial,trials=1,
                    scale_result='accepted',settings=' '.join(spec),refused='calibration gap')
    threshold=(lower+high)/2
    return dict(training=f'{low} {high} {index}',structural=initial,trials=1,
                scale_result='accepted',settings=' '.join(spec),accepted=str(threshold))


def forecast(folder,tools):
    result=allocate_c23.forecast(folder,tools)
    trial=result.pop('D-split')
    result['D-first']=choose(trial,result['D-restore'])
    result['D-scale']=scale_reference(folder,tools,result['D-S'])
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
