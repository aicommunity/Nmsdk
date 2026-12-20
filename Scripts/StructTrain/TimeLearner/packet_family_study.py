"""S25 matched comparison. Allocation and evidence stay on the separate reader."""
from pathlib import Path
import json
import time
from .common_temporal_comparison import require, calibrate, digest, measure, evaluate, packet
from .common_temporal_allocation import verify_seal, training_controls, contrast_group
from .packet_project_worker import write, sha, properties
from .packet_project_reader import read, observation

FAMILIES = {'S':1,'RC':2,'full':0}
PHASES = ('part0','part1','part2','cold')
NODES = (17,11,4,17)


def sealed(folder):
    seal = folder/'sealed'
    c = read(seal/'commitment.json')
    design, prior = verify_seal(seal,c)
    return c,design,prior


def setup(folder, binary, methods, source=None):
    if source:
        import shutil
        folder.mkdir(parents=True)
        shutil.copytree(source/'reader/sealed',folder/'sealed')
    c,d,_ = sealed(folder)
    write(folder/'experiment.json',dict(binary=binary,design=c['design'],methods=methods,
                                      sealed=c['sealed'],start=time.time()))
    for m in methods:
        root=folder/m
        root.mkdir()
        write(root/(m+'-train.json'),job(folder,m,'train'))


def job(folder, m, phase, admission=None):
    c,d,_=sealed(folder)
    conf=read(folder/'experiment.json')
    require(m in conf['methods'] and c['design']==conf['design'] and c['sealed']==conf['sealed'],'family')
    method, family=m.split('-')
    params=dict(binary=conf['binary'],target=list(d.target.ticks),method=method,phase=phase,
                robust=True,baseline=FAMILIES[family],calibration=[list(x.ticks) for x in d.calibration[1:]])
    if phase=='train':
        return dict(params,inputs=[],model='',train=True,node=17,limit=3600 if method=='D' else 2100)
    require(phase in PHASES and admission and admission['variant']==m and
            admission['proof']['protocol']==c['design'] and
            digest(admission['proof'])==admission['sha'] and
            digest([admission['proof']['trained'],json.loads(admission['model'])])==admission['proof']['graph'],
            'no valid admission for this model')
    i=PHASES.index(phase)
    start=d.test.index(d.target) if i==3 else 11*i
    return dict(params,inputs=[list(x.ticks) for x in d.test[start:start+(1 if i==3 else 11)]],
                start=start,model=admission['model'],train=False,node=NODES[i],limit=600 if i==3 else 1800)


def allocate_new(folder, parent, binary, methods, commits):
    """One draw only, with C15 and all possible C15 training probes excluded."""
    import os
    from .common_temporal_allocation import seal, early_probes, middle_controls, check_contrasts
    prev, d, prior = sealed(parent)
    require(prev['design']=='0351111996e6102d4e1978bfbf3fd16bf814436a22706092fc42fd7b5274c837'
            and prev['sealed']=='3f91c6325b47af41e511b18bc13ae3f3a6b879726f7fdae49672c2025715a0b4',
            'S25 requires C15')
    decl=read(parent/'sealed/allocation.json')['declaration']
    ticks=d.target.ticks
    banned=list(dict.fromkeys([*prior,*d.calibration,*d.test,*training_controls(ticks),
                              *early_probes(ticks),*middle_controls(ticks)]))
    decl.update(name='S25-N',known_target=False, time=time.time(),commits=commits,binary=binary,
                previous_design=prev['design'],distant_from=decl['distant_from']+[list(ticks)],
                comparisons=methods,history=digest([q.identities(historical=True) for q in banned]),
                reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
                gate='one native fit per family, per-model admission after 51 windows, '
                     'reject without test on nonseparation, no retuning or new draw',
                prefix=dict(decl['prefix'],scope='D-full only'))
    folder.mkdir()
    write(folder/'declaration.json',decl)
    c=seal(folder/'sealed',os.urandom(32),banned,decl)
    new, _=sealed(folder)[1:]
    check_contrasts(new)
    setup(folder,binary,methods)
    return c
