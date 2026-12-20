"""One D355 repeat of C24 on a known target, no change of the sealed inputs."""
from pathlib import Path
import json
import subprocess
import sys
from .compare_c17 import replay, check_prediction
from .compare_packet_families import native
from .compare_c21 import output
from .packet_family_study import require, read, write, sealed, sha, setup

DECL='dc5347df41b9681ded1b7af4a5aca663dd468da6106e0345131f25807d97eff1'
BINARY='2713a0c1da22dd0c31ff2a894d83af1a54c9439d04f305880177030da9db25f8'
METHOD='D-scale'


def forecast(root,tmp):
    folder=root.parent/'C24'
    reg=read(root/'declaration.json')
    require(sha(root/'declaration.json')==DECL and sha(root/'d355-a.tar')==reg['source'],'precommit')
    q=read(folder/'D-S/D-S-train.json')
    require(q['train'] and not q['model'] and not q['inputs'] and q['target']==reg['training'],'training only')
    t=q['target']
    target=' '.join(map(str,t))+'\n'
    test=subprocess.check_output([tmp/'probe_d354'],input=target,text=True,timeout=240)
    import hashlib
    require(hashlib.sha256(test.encode()).hexdigest()==reg['fit_result'],'different correction')
    lines=test.splitlines()
    pos=list(map(int,lines[0].split()[1:4]))
    x,y,_=map(float,lines[1].split()[1:])
    require(abs(x)<=.02 and abs(y)<=.04 and lines[3].startswith('guarded '),'bounds')
    # Recompute the means and the admission threshold from the stored D-S
    # geometry with an independent simulator. No control input from the test set.
    parent=read(folder/'prediction.json')['D-S']
    spec=parent['settings'].split()
    require(list(map(int,spec[1:4]))==pos and list(map(int,spec[4:7]))==[1,86000000,86000000],'geometry')
    spec[7:]=[str(1+x),str(1+y)]
    rule=[*spec[:1],'.99',*spec[1:]]
    panel=[t,*q['calibration']]
    # The existing replay executable reads 33 rows. Padding repeats the target
    # only in this equation-level check, and is excluded from calibration.
    text=''.join(' '.join(map(str,row))+'\n' for row in [rule,*panel,*([t]*16)])
    out=subprocess.check_output([tmp/'packet_baselines','test'],input=text,text=True,timeout=240)
    peaks=[float(a.split()[1]) for a in out.splitlines()][:17]
    require(len(peaks)==17,'calibration')
    idx,_,gap=lines[3].split()[1:]
    high=peaks[0]
    low=high-float(gap)
    floor=max(low,max(peaks[1:]))
    require(high-floor>8.e-10,'predicted calibration refusal')
    return {METHOD:dict(settings=' '.join(spec),training=f'{low} {high} {idx}',
            structural=parent['training'],accepted=str((floor+high)/2))}


def prepare(root,tmp):
    pred=forecast(root,tmp)
    write(root/'prediction.json',pred)
    setup(root,BINARY,[METHOD])


def verify(root,tmp):
    c,d,h=sealed(root)
    require((c,d,h)==sealed(root.parent/'C24'),'panel change')
    require(c['sealed']==read(root/'declaration.json')['sealed'],'changed holdout')
    pred=forecast(root,tmp)
    require(read(root/'prediction.json')==pred and read(root/'experiment.json')['binary']==BINARY,'forecast')
    r,rows=native(root,METHOD)
    check_prediction(pred[METHOD],r)
    require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'panel order')
    free=replay(root,tmp,METHOD,r,rows)
    output(tmp,{METHOD:'C24R'},{METHOD:r},{METHOD:rows},{METHOD:free},rows)
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,results={METHOD:r})


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
