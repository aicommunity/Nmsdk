"""C27. One previously unobserved four-pulse target. No parameter selection by test outcome."""
import os
import time
from .common_temporal_comparison import packet
from pathlib import Path
from . import allocate_c26, guard_c20
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

BINARY='1557a4583307865c6b81ceca34f31a1c0cdf387393c43cf021540cbde69f206f'
PARENT='9c32dd79dcb914bf9df60314ad1ca588fc836b71a98d34a0147fd52229ceca24'
PRIOR_TEST='4c31bb886af079b92bbf062aaeca00e22cf7eed5ad336de86e4604b9e5a0f7e8'
PRIMARY=('D-S','D-RC','D-full','A-S','A-RC','A-full','A-coupled')
SECONDARY={'D-scale':'D-S','D-first':'D-S/D-full','A-route':'A-coupled'}
NODES={'D-scale':11,'A-coupled':4}
RULES=('One native fit per primary variant. Previously fixed calibrations and bounds. '
       'Run D-scale only on a changed proposal. '
       'Run D-first only on a successful contact transfer or distinct availability vs D-full. '
       'Run A-route for stem collisions or different physical path proposals. '
       'Use only training evidence for these choices. Never impute unobserved decisions.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C26','C27 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    extra=read(parent/'development/adjacent/declaration.json')['variants']
    for task,ticks in [('C17',(20,401,441,520)),('C19',(20,418,458,520))]:
        require(extra[task]['earlier']==list(ticks),'changed neighbourhood')
        require(packet(ticks) not in banned,'recorded diagnostic overlap')
        banned.append(packet(ticks))
    # D378/A306 registered and presented after the C26 first attempts.
    midpoint=packet((20,147,214,520))
    require(midpoint not in banned,'repeated supplement')
    banned.append(midpoint)
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C27',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed A295a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['scientific_question']='Will both normalised threshold distances remain larger in the axonal model, with the dendritic model firing earlier?'
    d['prediction']='Joint first fits D-full/A-full. Secondary structural contrast D-S/A-S. On a training refusal only, substitute a nominal D-first stage 9 or A-coupled if actually admitted. Label separately. Never impute missing cases.'
    d['distances']='Free target peak minus threshold and threshold minus largest silent negative, each divided by free target peak. Require one target response at or after 520 and no false spike. Report decision failures first. No distances inferred from reset traces.'
    d['stop']='One new target. 16 calibration negatives and 32 common test negatives. One cold replay. No retuning or replacement target. Supplementary middle control for D-scale and A-coupled if applicable.'
    d['methods_source']='ShortPacket.ru.md, D373/D374 and A302/A303. A295a, unchanged bounds.'
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C27' and reg['binary']==BINARY and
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


forecast=allocate_c26.forecast


def selection(pred):
    methods,excluded=allocate_c26.selection(pred)
    reference=pred['D-S']
    scale=pred['D-scale']
    if scale.get('settings')==reference.get('settings'):
        require('settings' in reference and scale['training']==reference['training'],
                'same contacts with different predictions')
        methods.remove('D-scale')
        excluded['D-scale']='same contacts and nominal scales as D-S, not tested'
    return methods,excluded


def prepare(folder,tools):
    pred=forecast(folder,tools)
    methods,excluded=selection(pred)
    write(folder/'prediction.json',pred)
    write(folder/'selection.json',dict(native=methods,reference=excluded))
    setup(folder,BINARY,methods)
    guard_c20.declare(folder,NODES)
    return methods
