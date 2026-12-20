"""C17R uses the already known C17 allocation. No test inputs in either fit."""
from pathlib import Path
import shutil
from .packet_family_study import require, read, write, sha, setup, sealed

NEW=('D-tip','A-joint')
PARENT='f02b7584ad9e799834cf06fd64d805c2ed3040a7afbea28d01909d873a5398a6'


def forecast(root):
    return {m:dict(line.split(' ',1) for line in
                   (root/'open'/('C17-'+m[0]+'.ref')).read_text().splitlines()) for m in NEW}


def prepare(root,binary,commits):
    parent=root.parent/'C17'
    require(sha(parent/'manifest.json')==PARENT,'wrong predecessor')
    root.mkdir()
    shutil.copytree(parent/'sealed',root/'sealed')
    c,d,_=sealed(root)
    src=root.parent/'c17rprep'
    o=root/'open'
    o.mkdir()
    for pat in ('*.in','A-*.txt','D.txt','*.ref'):
        for f in src.glob(pat):shutil.copyfile(f,o/f.name)
    write(root/'prediction.json',forecast(root))
    write(root/'protocol.json',dict(known=True,binary=binary,commits=commits,parent=PARENT,
          design=c['design'],sealed=c['sealed'],forecast=sha(root/'prediction.json'),
          reader={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},
          controls={'D-tip':[20,402,442,520],'A-joint':[20,70,421,520]},
          history='one prior pulse 100 ticks before first onset, equations only, no refit',
          gate='one native fit and separate admission, same 32, no retry or parameter changes'))
    setup(root,binary,list(NEW))
