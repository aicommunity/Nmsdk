"""C17, one independent C13 split for the frozen C16R and earlier learners."""
from pathlib import Path
import os
import subprocess
import time
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

METHODS=('D-S','D-R','D-RC','D-full','D-gap','A-S','A-RC','A-if','A-full','A-sync')
BINARY='92a5cf7d2cc6ad384ec525101647d05bbe28487fda4068c94ed855a35e28dfe3'
PARENT='c6e49233ffe772d9b43064bc64287477a2e0fe02399bc18c56025d76f90deb95'
PRIOR_TEST='15ee00885b2bbfeca7cf90614604d7f2c64489a69fbc3d742317951401a555f2'


def history(parent):
    c,d,h=sealed(parent)
    require(c['design']==PARENT and c['sealed']==PRIOR_TEST,'C17 requires C16')
    decl=read(parent/'sealed/allocation.json')['declaration']
    require(decl['name']=='C16','previous name')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


def allocate(folder,parent,commits):
    d,banned,centers=history(parent)
    d.update(name='C17',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             previous_design=PARENT,distant_from=centers,comparisons=list(METHODS),
             conditional='A-if only on nominal collision',
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
             gate='per-model admission, no substitution, no second draw or retuning')
    folder.mkdir()
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',os.urandom(32),banned,d)
    verify(folder,parent)

    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require(c['declaration']==digest(reg) and reg['name']=='C17' and reg['binary']==BINARY
            and reg['previous_design']==PARENT and h==tuple(prior)
            and reg['history']==digest([q.identities(historical=True) for q in prior])
            and reg['comparisons']==list(METHODS) and reg['distant_from']==centers,
            'declaration or previous exclusions')
    check_contrasts(d)
    require(set(middle_controls(d.target.ticks)).isdisjoint(d.calibration+d.test)
            and len(set(d.calibration+d.test))==49
            and set(h).isdisjoint(d.calibration+d.test),'overlap')
    distance=min(max(abs(x-y) for x,y in zip(p,d.target.ticks)) for p in centers)
    require(distance>20,'old neighbourhood')
    return distance


def forecast(folder,bin_dir):
    t=sealed(folder)[1]
    x=dict(target=t.target.ticks,calibration=[q.ticks for q in t.calibration[1:]])
    txt=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
    out={}
    for m in METHODS:
        if m.endswith('full'):continue
        tool='check_packet_restricted' if m in ('D-R','A-if') else 'packet_baselines'
        if m in ('D-gap','A-sync'):tool='check_c17_selective'
        p=subprocess.run([bin_dir/tool,m],input=txt,text=True,capture_output=True,timeout=240)
        require(p.returncode in (0,2),'unexpected equation exit')
        out[m]=dict(line.split(' ',1) for line in p.stdout.splitlines())
    s=subprocess.check_output([bin_dir/'check_packet_stability',*map(str,x['target'][1:3]),
                               '--recover'],text=True,timeout=240)
    for line in s.splitlines():
        i,*v=line.split()
        out['DA'[int(i)]+'-full']=(dict(refused=' '.join(v[1:])) if v[0]=='error' else
                                    dict(training=f'{v[2]} {v[3]} {v[5]}'))
    require(set(out)==set(METHODS),'missing variant')
    return out


def scheduled(pred):
    require(set(pred)==set(METHODS),'missing predictions')
    if pred['A-if'].get('collision')=='0':
        for k in ('training','settings','accepted','refused'):
            require(pred['A-if'].get(k)==pred['A-S'].get(k),'unverified equivalence')
        return [m for m in METHODS if m!='A-if']
    return list(METHODS)
