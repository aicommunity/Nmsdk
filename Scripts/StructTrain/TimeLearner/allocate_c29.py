"""C29. Freeze one C13 design before any fit. Preserve the C13 contrast counts."""
import os
from pathlib import Path
import time
from .common_temporal_comparison import packet
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed

from .allocate_c28 import BINARY, PRIMARY, SECONDARY, NODES, forecast, selection, prepare

PARENT='90565c4fd435ae2a883190eaf369e935df1b61f8acc295f9bcb78c37ea369f3a'
PRIOR_TEST='0a48c5f4873d5643a7edcdfbdec827ac2d6c4a61d0c0bd285c75259799169c9c'
RULES=('One C13 draw without requiring a middle pair. No model-based filtering. '
       'Split contacts first, then D-full on failed separation only, and D-direct only after '
       '14 unsuccessful projection steps. Never switch after calibration. '
       'A-coupled with nominal stem. Add A-route only for training onset collision.')


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C28','C29 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    for study,task,ticks in [('D403','C28',(20,338,378,520)),
                             ('D409','C17',(20,401,443,520)),
                             ('D409','C28',(20,338,380,520))]:
        past=read(parent.parent/study/'shift/declaration.json')['cases']
        require(past[task]['ticks']==list(ticks) and packet(ticks) not in banned,'changed shift')
        banned.append(packet(ticks))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.pop('rejected',None)
    d.update(name='C29',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             training_rules='fixed D395a release, one fit, no tuning by recognition inputs',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,require_middle=False,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))})
    d['budget_seconds']['guard']=600
    d['scientific_question']='Does the fixed training-only decision retain separability on an unconditioned assignment?'
    d['prediction']='D-staged and A-coupled: one target response and zero false positives if admitted. Record failures separately. Test the realised branch only.'
    d['support']='C13 contrasts; reserve possible middle pairs without requiring one.'
    d['auxiliary']='Optional middle pair, outside the 32. Admitted dendritic fits and A-coupled. Label training exposure separately.'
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
    require(c['declaration']==digest(reg) and reg['name']=='C29' and reg['binary']==BINARY and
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
