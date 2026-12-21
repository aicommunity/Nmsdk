"""Cross check structural and direct decisions independently of the staged project."""
from pathlib import Path
import json
import sys
import time
from .packet_family_study import require, read, write, sha, sealed, training, job, check_run
from .packet_project_reader import observation
from .compare_c16 import windows
from . import compat_staged
from .compat_staged import BINARY

M='D-staged'
REF={'C16':('C16R2','D-direct'),'C18':('C18','D-full'),'C23':('C23','D-split')}


def forecast(root,k):
    folder=root/k
    summary=read(root.parent/'C16R2/coverage.json')[k]['D']
    first=read(root.parent/k/'D-S/D-S-train.json')
    require(first['train'] and not first['inputs'] and not first['model'],'fit inputs')
    record=read(folder/M/(M+'-train.json'))
    require(record==dict(first,binary=BINARY,baseline=13),'preassigned training')
    name,model=REF[k]
    prev=root.parent/name
    require(sealed(folder)==sealed(prev)==sealed(root.parent/k),'controls')
    q=read(prev/'prediction.json')[model]
    initial=read(root.parent/k/'D-S/training.json')['evidence']
    ref=read(prev/model/'training.json')
    prior=json.loads(ref['model'])
    require(summary['stage']=={'D-direct':12,'D-split':9,'D-full':0}[model] and
            abs(summary['threshold']-prior['threshold'])<1e-12,'stage or threshold')
    if model=='D-full':
        q.update(settings='1 '+' '.join(str(i) for i in summary['settings'][:8]))
    split=model=='D-split'
    step=prior if split else initial
    p=step['stability']
    return {M:dict(q,first=dict(edits=step['edits'],training=f"{p['low']} {p['high']} {p['limiter']}"),
                   selected=summary['stage'],steps=summary['steps'])}


def admit(root,k):
    dest=root/k
    a=training(dest,M)
    require(a['windows']==51 and not a['error'],'staged training')
    a['released']=time.time()
    write(dest/M/'training.json',a)
    write(dest/M/(M+'-cold.json'),job(dest,M,'cold',a))


def review(root,k):
    dest=root/k
    require(read(dest/'prediction.json')==forecast(root,k),'changed reference')
    a=read(dest/M/'training.json')
    require(a==dict(training(dest,M),released=a['released']),'report')
    p,task,cost,_=check_run(dest,M,'cold',a)
    rows,model,_,graph=observation(p,task)
    require(model==json.loads(a['model']) and graph==a['proof']['graph'] and len(rows)==1,'reload')
    name,m=REF[k]
    old=root.parent/name/m
    previous=json.loads(read(old/'training.json')['model'])
    require(model['request']==previous['request'] and model['threshold']==previous['threshold'],'parameters')
    equal={}
    for phase,n in [('train',51),('cold',1)]:
        left=windows(old/(m+'-'+phase))
        right=windows(dest/M/(M+'-'+phase))
        match=[a==b for a,b in zip(left,right,strict=True)]
        require(len(match)==n,'record count')
        equal[phase]=sum(match)
    return dict(reference=[name,m],equal=equal,selected=model['selected_baseline'],
                steps=model['projection_steps'],threshold=model['threshold'],cpu=a['cpu'],cold_cpu=cost['cpu'],
                tick=model['confirmed_tick'])


def verify(root):
    decl=read(root/'declaration.json')
    require(decl['cases']=={k:list(v) for k,v in REF.items()} and decl['binary']==BINARY
            and decl['protocol']==sha(root/'protocol395.txt') and decl['source']==sha(root/'source.tar')
            and decl['previous']==sha(root.parent/'C16R2/manifest.json'),'provenance')
    return dict(stages={k:review(root,k) for k in REF},compatibility=compat_staged.verify(root))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,indent=2,sort_keys=True))
