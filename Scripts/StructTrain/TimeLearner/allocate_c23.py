"""C23. One previously unobserved four-pulse target. No parameter selection by test outcome."""
import os
import subprocess
import time
from pathlib import Path
from . import allocate_c22, guard_c20
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

BINARY='10895dd4662bbf04faebaf66d1e8a70b9a2d071a3c6dd51bdedfb4890b144970'
PARENT='52043085efd727a0fa624a5ec86a34a13d58053d8d9b78c6b06c67b71258f1e6'
PRIOR_TEST='e0db3ad045d054909f312c889cf084d838b4c4c9446d72523b935e0a7a5aff7c'
PRIMARY=('D-S','D-RC','D-full','D-restore','A-S','A-RC','A-full','A-route')
SECONDARY={'D-split':'D-S','A-joint':'A-route'}
NODES={'D-restore':11,'A-route':4}
RULES=('Same training and admission per method. D-split runs on transfer only. '
       'With no admissible transfer its exact D-S proposal is evaluated once. '
       'Run A-joint separately only for a stem collision and a change of training admission versus A-S.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C22','C23 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected')
    d.update(name='C23',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D341a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C23' and reg['binary']==BINARY and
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
    d=sealed(folder)[1]
    result=allocate_c22.forecast(folder,tools,requested=(*PRIMARY,'A-joint'))
    result={k:result[k] for k in (*PRIMARY,'A-joint')}
    raw=' '.join(map(str,d.target.ticks))+'\n'
    fields=subprocess.check_output([tools/'bounds_d342'],input=raw,text=True,timeout=240).split()
    require(len(fields)==16 and list(map(int,fields[:2]))==list(d.target.ticks[1:3]),'contact rule')
    low,high,limiter=map(float,result['D-S']['training'].split())
    require(abs(high-low-float(fields[4]))<1e-12 and limiter==int(fields[3]),'initial fit')
    if fields[6]=='1':
        text=''.join(' '.join(map(str,p.ticks))+'\n' for p in d.calibration)
        out=subprocess.check_output([tools/'split_contacts','train'],input=text,text=True,timeout=240)
        value=dict(line.split(' ',1) for line in out.splitlines())
        a,b,_=map(float,value['training'].split())
        require(abs(b-a-float(fields[7]))<1e-12 and value['original']==result['D-S']['training'],
                'independent split forecast')
    else:
        require(fields[6]=='0' and fields[4]==fields[7] and fields[12:]==['0']*4,'unexpected transfer')
        value=dict(result['D-S'],same='D-S')
    result['D-split']=dict(value,rule=fields)
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing prediction')
    actual=list(PRIMARY)
    other={}
    if pred['D-split'].get('same')=='D-S':
        require(pred['D-split']==dict(pred['D-S'],same='D-S',rule=pred['D-split']['rule'])
                and pred['D-split']['rule'][6]=='0','false equivalence')
        other['D-split']='no transfer, D-S proposal, no separate run'
    else:
        require(pred['D-split']['rule'][6]=='1' and 'position' in pred['D-split'],'missing transfer')
        actual.append('D-split')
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
