"""D358. Verify the smallest positive training gap in the D357 historical study."""
from pathlib import Path
import json
import sys
from .compare_c17 import replay, check_prediction
from .compare_packet_families import native
from .compare_c21 import output
from .packet_family_study import require, read, write, sealed, sha, setup
from . import guard_c20

BINARY='4e5b4ca2068d070fbc60f9d5272d5a3cefdea47437141d40adaa4ea70b67e103'
METHOD='D-scale'
NODES={METHOD:11}


def forecast(parent):
    survey=parent/'C24/development/limits.json'
    data=read(survey)
    _,task=min((v['training_gap'],k) for k,v in data.items() if v.get('admitted'))
    require(task=='C20','changed selection')
    v=data[task]
    item=read(parent/task/'prediction.json')['D-S']
    require(sha(parent/task/'D-S/D-S-train.json')==v['source'],'target')
    row,=[i for i in (parent/'C24/development/bounds.txt').read_text().split('case C20\n')[1]
          .split('case ')[0].splitlines() if i.startswith('guarded ')]
    return {METHOD:dict(settings=' '.join(v['settings']),accepted=str(v['threshold']),
          training=f"{v['low']} {v['high']} {row.split()[1]}",structural=item['training'])}


def prepare(root):
    pred=forecast(root.parent)
    write(root/'prediction.json',pred)
    setup(root,BINARY,[METHOD])
    guard_c20.declare(root,NODES)


def verify(root,tmp):
    c,d,h=sealed(root)
    require((c,d,h)==sealed(root.parent/'C20R'),'panel change')
    reg=read(root/'declaration.json')
    require(reg['sealed']==c['sealed'] and reg['known_target'] and reg['binary']==BINARY and
            sha(root/'source.tar')==reg['source'],'study')
    pred=forecast(root.parent)
    require(read(root/'prediction.json')==pred and read(root/'experiment.json')['binary']==BINARY,'forecast')
    r,rows=native(root,METHOD)
    check_prediction(pred[METHOD],r)
    require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'panel order')
    free=replay(root,tmp,METHOD,r,rows)
    r['guard']=guard_c20.verify(root,METHOD,NODES)
    output(tmp,{METHOD:'D358'},{METHOD:r},{METHOD:rows},{METHOD:free},rows)
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,results={METHOD:r})


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
