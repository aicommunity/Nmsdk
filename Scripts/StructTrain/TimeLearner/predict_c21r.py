"""Known C21 target, unaffected A models stay frozen. No test access before D admission."""
from pathlib import Path
import shutil
import subprocess
from .packet_family_study import require, read, write, sealed, sha, setup
from .allocate_c21 import BINARY, PRIMARY

METHOD='D-early'
DESIGN='5c56a9a12360d3f1e6b849e6172ab0f0c32fec5cc8206698dc5a90332c65b603'
PANEL='aa4d509acd72048a6cf2f6229aa682617fcacb8680a3ee21d2f8e54f6a483708'


def forecast(parent,exe):
    j=read(parent/'D-pair/D-pair-train.json')
    require(j['train'] and not j['inputs'] and not j['model'] and len(j['calibration'])==16,'open rows')
    data=''.join(' '.join(map(str,row))+'\n' for row in [j['target'],*j['calibration']])
    out=subprocess.check_output([exe,METHOD],input=data,text=True,timeout=240)
    return {METHOD:dict(line.split(' ',1) for line in out.splitlines())}


def prepare(root,binary,commits,exe):
    parent=root.parent/'C21'
    c,d,_=sealed(parent)
    require(c['design']==DESIGN and c['sealed']==PANEL and read(parent/'experiment.json')['binary']==BINARY,
            'requires original C21')
    failed={}
    for m in PRIMARY:
        if not m.startswith('D-'):continue
        f=parent/m/'training.json'
        a=read(f)
        require(a['error'] and 'released' not in a and not list(f.parent.glob('*-part*.json')),'prior admission')
        failed[m]=sha(f)
    pred=forecast(parent,exe)
    require(pred[METHOD]['branch'].split()[:3]==['2','1','-3'] and
            'accepted' in pred[METHOD],'D333 prediction')
    root.mkdir(mode=0o700)
    shutil.copytree(parent/'sealed',root/'sealed')
    write(root/'prediction.json',pred)
    write(root/'protocol.json',dict(known_target=True,binary=binary,commits=commits,
          design=c['design'],sealed=c['sealed'],parent=sha(parent/'experiment.json'),
          failed=failed,forecast=sha(root/'prediction.json'),
          reader={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},
          gate='one native D fit, same 16 and 32. No A reruns, no retuning'))
    setup(root,binary,[METHOD])
