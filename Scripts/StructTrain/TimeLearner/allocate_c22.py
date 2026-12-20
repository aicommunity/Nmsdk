"""C22, one draw on the existing 25 ms protocol. A reference is never scored as a native run."""
from pathlib import Path
import subprocess
import time
from . import guard_c20
from .common_temporal_allocation import (training_controls, early_probes, middle_controls,
                                         seal, check_contrasts)
from .packet_family_study import require, read, write, digest, sha, sealed, setup

BINARY='78344c1ca0c4823bb0a51f9bbb762fd61829492c6cdb8b7734bc41cbc3775ff8'
PARENT='5c56a9a12360d3f1e6b849e6172ab0f0c32fec5cc8206698dc5a90332c65b603'
PRIOR_TEST='aa4d509acd72048a6cf2f6229aa682617fcacb8680a3ee21d2f8e54f6a483708'
PRIMARY=('D-S','D-RC','D-full','D-restore','A-S','A-RC','A-full','A-route')
SECONDARY={'D-early':'D-restore','D-gap':'D-RC','A-joint':'A-S'}
NODES={'D-restore':11,'A-route':4}
RULES='primary projects, additional native control only on change in training separation'


def history(parent):
    c,d,h=sealed(parent)
    decl=read(parent/'sealed/allocation.json')['declaration']
    require((c['design'],c['sealed'])==(PARENT,PRIOR_TEST) and decl['name']=='C21','C22 predecessor')
    t=d.target.ticks
    banned=list(dict.fromkeys([*h,*d.calibration,*d.test,*training_controls(t),
                                *early_probes(t),*middle_controls(t)]))
    return decl,banned,decl['distant_from']+[list(t)]


REJECTED='8587d91742ae1c13db12617fbf064d846b4f32d517a01b772aae65ea9ce0efe3'
EXPECTED='52043085efd727a0fa624a5ec86a34a13d58053d8d9b78c6b06c67b71258f1e6'


def original(rejected,prior):
    # The first reader stopped at contrast validation. No job files existed.
    require(sha(rejected/'sealed/commitment.json')==REJECTED and
            {f.name for f in rejected.iterdir()}=={'sealed','declaration.json'},'invalid predecessor')
    require(sha(rejected/'sealed/allocation.json')==
            'f212f78b437acbb23b80f7cf33b5aa783154045d507234cfe64266a5ffb0bafe','seed file')
    old=read(rejected/'sealed/allocation.json')
    decl=read(rejected/'declaration.json')
    info=read(rejected/'sealed/commitment.json')
    require(digest(decl)==info['declaration'] and old['declaration']==decl and
            decl['history']==digest([q.identities(historical=True) for q in prior])
            and decl['binary']==BINARY and decl['name']=='C22','wrong seed source')
    require(sha(rejected/'sealed/train.json')==info['train'],'original target')
    target=read(rejected/'sealed/train.json')['expected_source_ticks']
    require(set(middle_controls(target)).intersection(prior),'no historical conflict')
    return bytes.fromhex(old['seed'])


def allocate(folder,parent,commits,rejected):
    d,banned,centers=history(parent)
    seed=original(rejected,banned)
    d.update(name='C22',known_target=False,time=time.time(),commits=commits,binary=BINARY,
             rejected=REJECTED,previous_design=PARENT,distant_from=centers,comparisons=list(PRIMARY)+list(SECONDARY),
             auxiliary='reserved middle pair if present: admitted D-restore and A-route only',
             conditional=RULES,primary=list(PRIMARY),secondary=SECONDARY,
             history=digest([q.identities(historical=True) for q in banned]),
             reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
             gate='per-model admission, no substitution, no second draw or retuning')
    folder.mkdir(mode=0o700)
    write(folder/'declaration.json',d)
    commitment=seal(folder/'sealed',seed,banned,d)
    import shutil
    shutil.copytree(rejected,folder/'rejected')
    verify(folder,parent)
    return commitment


def verify(folder,parent):
    _,prior,centers=history(parent)
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    seed=original(folder/'rejected',prior)
    require(reg['rejected']==REJECTED and c['design']==EXPECTED and
            read(folder/'sealed/allocation.json')['seed']==seed.hex(),'different draw')
    require(c['declaration']==digest(reg) and reg['name']=='C22' and reg['binary']==BINARY
            and reg['previous_design']==PARENT and h==tuple(prior)
            and reg['history']==digest([q.identities(historical=True) for q in prior])
            and reg['comparisons']==list(PRIMARY)+list(SECONDARY) and reg['distant_from']==centers and
            reg['primary']==list(PRIMARY) and reg['secondary']==SECONDARY and
            reg['conditional']==RULES,'wrong protocol')
    for f,expected in reg['reader_versions'].items():
        require(sha(Path(__file__).parent/f)==expected,'changed reader '+f)
    check_contrasts(d)
    require(set(middle_controls(d.target.ticks)).isdisjoint(d.calibration+d.test)
            and len(set(d.calibration+d.test))==49
            and set(h).isdisjoint(d.calibration+d.test),'overlap')
    distance=min(max(abs(x-y) for x,y in zip(p,d.target.ticks)) for p in centers)
    require(distance>20,'old neighbourhood')
    return distance


def forecast(folder,bin_dir,requested=None):
    d=sealed(folder)[1]
    text=''.join(' '.join(map(str,row.ticks))+'\n' for row in d.calibration)
    result={}
    for m in ['D-S','D-RC','A-S','A-RC','A-joint','D-gap','D-restore','D-early','A-route']:
        if requested is not None and m not in requested:continue
        tool='packet_baselines'
        if m=='A-joint':tool='check_c17r_fit'
        if m=='D-gap':tool='check_c17_selective'
        if m in ('D-restore','D-early','A-route'):tool='check_c21_fit'
        p=subprocess.run([bin_dir/tool,m],input=text,text=True,capture_output=True,timeout=240)
        require(p.returncode in (0,2),'forecast error')
        result[m]=dict(line.split(' ',1) for line in p.stdout.splitlines())
    cmd=[bin_dir/'check_packet_stability',*map(str,d.target.ticks[1:3]),'--recover']
    for line in subprocess.check_output(cmd,text=True,timeout=240).splitlines():
        i,*v=line.split()
        result['DA'[int(i)]+'-full']=(dict(refused=' '.join(v[1:])) if v[0]=='error' else
                                       dict(training=f'{v[2]} {v[3]} {v[5]}'))
    return result


def selection(pred):
    require(set(pred)==set(PRIMARY)|set(SECONDARY),'missing predictions')
    def passed(r):
        if 'training' not in r:return False
        lo,hi,_=map(float,r['training'].split())
        return hi-lo>8.e-10
    actual=list(PRIMARY)
    other={}
    for m,b in SECONDARY.items():
        a,q=pred[m],pred[b]
        if m=='A-joint' and pred['A-route'].get('collision','').startswith('0 '):
            require(all(a.get(k)==pred['A-route'].get(k) for k in ('training','settings','accepted','refused')),
                    'unverified joint route')
            other[m]='same proposal as A-route'
        elif passed(a)!=passed(q):
            actual.append(m)
        elif 'settings' in a and all(a.get(k)==q.get(k) for k in ('training','settings','accepted')):
            other[m]='same proposal as '+b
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
