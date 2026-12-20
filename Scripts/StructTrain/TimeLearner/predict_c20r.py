"""Known target C20R. No new split and no worker receives a test before admission."""
from pathlib import Path
import shutil
from .packet_family_study import require, read, write, sealed, sha, setup
from . import guard_c20

NEW=('D-pair','A-edges')
NODES={'D-pair':11,'A-edges':4}
PARENT='5f424aed4ae846cf5d9de39f7274425f9c1b7c2843945abfc1614ccb2f2d1019'


def forecast(root):
    return {m:dict(line.split(' ',1) for line in
            (root/'open'/(m+'.ref')).read_text().splitlines()) for m in NEW}


def prepare(root,binary,commits):
    parent=root.parent/'C20'
    require(sha(parent/'manifest.json')==PARENT,'changed C20')
    for f,h in read(parent/'manifest.json').items():
        require(sha(parent/f)==h,'changed C20 data')
    old=read(parent/'summary.json')
    require(len(old['results'])==12 and all(q['error'] and q['observed']==0
            for q in old['results'].values()),'prior observations')
    root.mkdir(mode=0o700)
    shutil.copytree(parent/'sealed',root/'sealed')
    c,d,_=sealed(root)
    require(all(c[k]==old[k] for k in ('design','sealed')),'reallocated')
    src=root.parent/'c20rdev'
    out=root/'open'
    out.mkdir()
    for name in ['D.txt','A.txt','C20.in',*[m+'.ref' for m in NEW]]:
        shutil.copyfile(src/name,out/name)
    write(root/'prediction.json',forecast(root))
    write(root/'protocol.json',dict(known_target=True,binary=binary,commits=commits,parent=PARENT,
          design=c['design'],sealed=c['sealed'],forecast=sha(root/'prediction.json'),
          reader={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},
          controls='12 failed C20 runs re-read separately, original training and calibration inputs',
          gate='one native fit each, 51 windows, same 32 negatives, cold reload, no retry',
          diagnostic='C20 reserved auxiliary middle pair, excluded from comparison'))
    setup(root,binary,list(NEW))
    guard_c20.declare(root,NODES)
