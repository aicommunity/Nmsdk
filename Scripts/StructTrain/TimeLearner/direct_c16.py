"""D390. Transfer to C16, already opened. Compare C16R and D-direct without refitting either reference."""
import json
from pathlib import Path
import shutil
import sys
import time
from .compare_direct import BINARY, METHOD, NODES, forecast
from .packet_family_study import require, read, write, sealed, sha, setup, digest
from .compare_c17 import replay, check_prediction
from .compare_packet_families import native
from .compare_c21 import output
from . import guard_c20

PARENT='c6e49233ffe772d9b43064bc64287477a2e0fe02399bc18c56025d76f90deb95'
EXTRA=[20,225,265,520]


def sources(root):
    parent=root.parent/'C16'
    ref=root.parent/'C16R'
    c,d,h=sealed(parent)
    require(c['design']==PARENT and sealed(ref)==(c,d,h),'source panel')
    return dict(design=PARENT,sealed=c['sealed'],parent=sha(parent/'manifest.json'),
                reference=sha(ref/'manifest.json'),reader=sha(Path(__file__)),
                supplements=[EXTRA],known_target=True,binary=BINARY)


def prepare(root,parent,binary,commits,tmp):
    require(binary==BINARY and parent==root.parent/'C16','source project')
    src=sources(root)
    pred=forecast(parent,tmp/'check_direct')
    root.mkdir(mode=0o700)
    shutil.copytree(parent/'sealed',root/'sealed')
    write(root/'prediction.json',pred)
    write(root/'protocol.json',dict(src,commits=commits,forecast=sha(root/'prediction.json'),
          gate='one fit only, at most 12 steps, no retuning',time=time.time(),
          prediction='One spike on target. No spike on the old 32 inputs or the supplementary training pair.'))
    setup(root,binary,[METHOD])
    guard_c20.declare(root,NODES)


def verify(root,tmp):
    parent=root.parent/'C16'
    c,d,h=sealed(root)
    reg=read(root/'protocol.json')
    require((c,d,h)==sealed(parent) and all(reg[k]==v for k,v in sources(root).items())
            and reg['forecast']==sha(root/'prediction.json'),'parent')
    pred=forecast(parent,tmp/'check_direct')
    require(pred==read(root/'prediction.json') and read(root/'experiment.json')['binary']==BINARY,'forecast')
    r,rows=native(root,METHOD)
    check_prediction(pred[METHOD],r)
    require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'panel order')
    free=replay(root,tmp,METHOD,r,rows)
    r['guard']=guard_c20.verify(root,METHOD,NODES)
    require(r['guard']['ticks']==EXTRA,'guard')
    previous={}
    for task,m in [('C16R','D-gap'),('C16R','A-sync'),('C16','A-S'),('C16','A-RC'),('C16','A-full')]:
        folder=root.parent/task/m
        old=read(folder/'result.json')
        require(old['complete'] and old['cold_equal'] and old['protocol']==PARENT
                and old['admission']==digest(read(folder/'training.json')['proof']),'old run')
        pairs=list(zip(old['classified'],rows,strict=True))
        require(all(a['ticks']==list(b['ticks']) for a,b in pairs),'different inputs')
        previous[m]=dict(target=old['target']['spikes'],fp=old['false_positives'],
                         changes=[dict(ticks=a['ticks'],before=a['spikes'],after=b['spikes'])
                                  for a,b in pairs if a['spikes']!=b['spikes']])
    output(tmp,{METHOD:'C16R2'},{METHOD:r},{METHOD:rows},{METHOD:free},rows)
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                results={METHOD:r},changes=previous)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
