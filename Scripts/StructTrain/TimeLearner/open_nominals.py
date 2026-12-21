"""Remaining eligible historical targets only. No test replay."""
import json
from pathlib import Path
import subprocess
import sys
nms=['S25-N',*['C'+str(i) for i in range(16,28)]]
def inputs(name):
    folder=Path(name) if name!='S25-N' else Path('S25/S25-N')
    j=json.loads((folder/'D-S/D-S-train.json').read_bytes())
    assert j['train'] and not j['inputs'] and not j['model'] and len(j['calibration'])==16
    return folder,j
direct=[]
preset=[]
for name in nms:
    base,j=inputs(name)
    _,x,y,_=j['target']
    if x-20<y-x and y-x>40 and y+20<=480 and name not in ('C20','C26'):direct.append(name)
    if name!='C20' and json.loads((base/'A-S/training.json').read_bytes())['error']:preset.append(name)
assert direct==['C16','C17','C19'] and preset==['C17','C25']
def data(name):
    _,j=inputs(name)
    return ''.join(' '.join(map(str,row))+'\n' for row in [j['target'],*j['calibration']])
for name in direct:
    p=subprocess.run([Path(sys.argv[1])/'check_direct','D-direct'],input=data(name),
                     text=True,capture_output=True,timeout=240)
    assert p.returncode in (0,2)
    print(name,p.returncode)
    print(p.stdout.strip())
r=json.loads(json.loads(Path('C20R/A-edges/training.json').read_bytes())['model'])['request']
s=str(r['gain'])+' '+str(r['turn_on'])+'\n'
for name in preset:s+=name+'\n'+data(name)
print(subprocess.check_output([Path(sys.argv[1])/'fixed_preset','axon-only'],input=s,text=True,timeout=240).strip())
