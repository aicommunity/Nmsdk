"""First C21 exposure. Freeze before choosing a single target and neighbourhood."""
from pathlib import Path
import os
import subprocess
import time
from . import allocate_c20
from .packet_family_study import require, read, write, digest, sha, sealed, setup
from .common_temporal_allocation import seal, check_contrasts, middle_controls
from . import guard_c20

BINARY='cc67a7e495571f6f2c6a83cfca0b1bfb9c0da0a1279fb1d7e8e2773d12c40c67'
PARENT='779ad006e4667f10b7a22e2a18d12b6ab94306c31c7787fbc74d04b9a130f677'
PRIOR_TEST='12e4258df08c4970bf1051dae9f9107cec6ae04309bc3b371558d53c38eb0eb3'
METHODS=(*allocate_c20.METHODS,'D-pair','A-edges','A-route')
PRIMARY=('D-S','D-RC','D-full','D-pair','A-S','A-RC','A-full','A-route')
NODES={'D-pair':11,'A-route':4}
RULES='primary projects, conditional secondary controls only for distinct training outcomes'


def history(parent):
    c,_,_=sealed(parent)
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST),'C21 requires C20')
    from .common_temporal_allocation import training_controls, early_probes
    _,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require(decl['name']=='C20','previous name')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.update(name='C21',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(METHODS),
             auxiliary='reserved middle pair if present: admitted D-pair and A-route only',
             conditional=RULES,primary=list(PRIMARY),
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
             gate='per-model admission, no substitution, no second draw or retuning')
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C21' and reg['binary']==BINARY
            and reg['previous_design']==PARENT and h==tuple(prior)
            and reg['history']==digest([q.identities(historical=True) for q in prior])
            and reg['comparisons']==list(METHODS) and reg['distant_from']==centers and
            reg['primary']==list(PRIMARY) and reg['conditional']==RULES,'wrong protocol')
    for f,expected in reg['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==expected,'changed reader '+f)
    check_contrasts(d)
    require(set(middle_controls(d.target.ticks)).isdisjoint(d.calibration+d.test)
            and len(set(d.calibration+d.test))==49
            and set(h).isdisjoint(d.calibration+d.test),'overlap')
    distance=min(max(abs(x-y) for x,y in zip(p,d.target.ticks)) for p in centers)
    require(distance>20,'old neighbourhood')
    return distance


def forecast(folder,bin_dir):
    result=allocate_c20.forecast(folder,bin_dir)
    d=sealed(folder)[1]
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    for m in ('D-pair','A-edges','A-route'):
        p=subprocess.run([bin_dir/'check_c21_fit',m],input=text,text=True,capture_output=True,timeout=240)
        require(p.returncode in (0,2),'forecast error')
        result[m]=dict(line.split(' ',1) for line in p.stdout.splitlines())
    return result


def selection(pred):
    require(set(pred)==set(METHODS),'missing predictions')
    # Never choose a learner on calibration performance. Secondary interventions
    # are run if they change the sign of the training gap relative to their control.
    def separated(m):
        q=pred[m]
        if 'training' not in q:return False
        lo,hi,_=map(float,q['training'].split())
        return hi-lo>8.e-10
    extra={'D-R':'D-S','D-gap':'D-RC','D-tip':'D-gap','A-if':'A-S',
           'A-sync':'A-S','A-joint':'A-route','A-edges':'A-route'}
    actual=list(PRIMARY)
    other={}
    for m,b in extra.items():
        # A-route chooses A-joint exactly when there is no collision.
        # In this case A-if and A-edges both reduce to A-S.
        if pred['A-route'].get('collision','').startswith('0 ') and m in ('A-joint','A-edges','A-if'):
            alias='A-route' if m=='A-joint' else 'A-S'
            require(all(pred[m].get(k)==pred[alias].get(k) for k in ('training','settings','refused')),
                    'unverified nominal equivalence')
            other[m]='same proposal as '+alias
            continue
        fields=('settings','training','stem','refused')
        if all(pred[m].get(k)==pred[b].get(k) for k in fields) and 'settings' in pred[m]:
            other[m]='same proposal as '+b
        elif separated(m)!=separated(b):
            actual.append(m)
        else:
            other[m]='equations only'
    return actual,other


def prepare(folder,bin_dir):
    pred=forecast(folder,bin_dir)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
