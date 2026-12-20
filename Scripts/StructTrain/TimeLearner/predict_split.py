"""D341. Known targets only. One native fit per separated, representable proposal."""
import subprocess
import shutil
from .packet_family_study import require, read, write, sha, setup, sealed

METHOD='D-split'


def forecast(parent,exe):
    j=read(parent/'D-S/D-S-train.json')
    require(j['train'] and not j['inputs'] and not j['model'] and len(j['calibration'])==16,'open rows')
    data=''.join(' '.join(map(str,row))+'\n' for row in [j['target'],*j['calibration']])
    out=subprocess.check_output([exe,'train'],input=data,text=True,timeout=240)
    pred=dict(line.split(' ',1) for line in out.splitlines())
    base=read(parent/'prediction.json')['D-S']
    require(base['training']==pred['original'] and 'accepted' in pred,'different initial geometry')
    return {METHOD:pred}


def prepare(root,parent,binary,commits,exe):
    c,d,_=sealed(parent)
    require(parent.name in ('C21','C22','C15','S25-N') and read(parent/'D-S/training.json')['error']=='packet_training_gap',
            'not an open D-S control')
    pred=forecast(parent,exe)
    root.mkdir(mode=0o700)
    shutil.copytree(parent/'sealed',root/'sealed')
    write(root/'prediction.json',pred)
    write(root/'protocol.json',dict(known_target=True,binary=binary,commits=commits,
          design=c['design'],sealed=c['sealed'],parent=sha((parent if (parent/'manifest.json').exists() else parent.parent)/'manifest.json'),
          forecast=sha(root/'prediction.json'),nominal_ohms=344000000,total_contacts=12,
          gate='one native D fit, same 16 and 32. Recorded goals. No retuning'))
    setup(root,binary,[METHOD])
