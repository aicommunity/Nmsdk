"""D421/A348. Verify fixed-contact decisions against previously observed responses."""
from pathlib import Path
import json
import sys
from .packet_family_study import require, read, sha, sealed, training, job, check_run
from .packet_project_reader import observation
from .compare_c16 import windows
from . import compat_fixed
from .compat_fixed import BINARY

M='D-fixed'
REF={'C25':('C25','D-S'),'C17':('D400/C17','D-transfer'),'C23':('C23','D-split'),
     'C28':('D400/C28','D-transfer'),'C29':('D415/C29','D-translate')}


def forecast(root,k):
    folder=root/k
    summary=read(root.parent/'D419/summary.json')[k]['structural']
    first=read(root.parent/k/'D-S/D-S-train.json')
    require(first['train'] and not first['inputs'] and not first['model'],'fit inputs')
    record=read(folder/M/(M+'-train.json'))
    require(record==dict(first,binary=BINARY,baseline=17),'preassigned training')
    name,model=REF[k]
    prev=root.parent/name
    require(sealed(folder)==sealed(prev)==sealed(root.parent/k),'controls')
    q=read(prev/'prediction.json')[model]
    initial=read(root.parent/k/'D-S/training.json')['evidence']
    ref=read(prev/model/'training.json')
    if k=='C17':
        require(summary['status']=='train' and q['refused']=='training gap','refusal')
    else:
        prior=json.loads(ref['model'])
        require(abs(summary['threshold']-prior['threshold'])<1e-12,'threshold')
    require(summary['stage']=={'D-S':9,'D-split':9,'D-transfer':14,'D-translate':16}[model],'stage')
    step=ref['evidence'] if k in ('C23','C25') else initial
    p=step['stability']
    if k=='C25':q.update(unsplit=[15,56],trials=0)
    return {M:dict(q,first=dict(edits=step['edits'],training=f"{p['low']} {p['high']} {p['limiter']}"),
                   selected=summary['stage'])}


def review(root,k):
    dest=root/k
    require(read(dest/'prediction.json')==forecast(root,k),'changed reference')
    a=read(dest/M/'training.json')
    name,m=REF[k]
    old=root.parent/name/m
    ref=read(old/'training.json')
    if k=='C17':
        require(json.loads(json.dumps(training(dest,M),allow_nan=False))==a and a['error']=='packet_training_gap' and a['windows']==2
                and a['evidence']['request']==ref['evidence']['request'] and 'released' not in a
                and not (dest/M/(M+'-cold.json')).exists(),'unexpected release')
        return dict(error=a['error'],windows=2,selected=a['evidence']['selected_baseline'],cpu=a['cpu'])
    require(a==dict(training(dest,M),released=a['released']),'report')
    p,task,cost,_=check_run(dest,M,'cold',a)
    rows,model,_,graph=observation(p,task)
    require(model==json.loads(a['model']) and graph==a['proof']['graph'] and len(rows)==1,'reload')
    previous=json.loads(ref['model'])
    r=previous['request'].copy()
    if k=='C25':
        require(r.pop('middle_contacts')==1 and r.pop('shared_resistance')==r['resistance']==86000000,
                'equivalent conductance')
        r.update(branch_counts=[0,4,4,4],resistance=344000000)
    require(model['request']==r and abs(model['threshold']-previous['threshold'])<1e-12
            and model['confirmed_tick']==previous['confirmed_tick'],'parameters')
    equal={}
    for phase,n in [('train',51),('cold',1)]:
        left=windows(old/(m+'-'+phase))
        right=windows(dest/M/(M+'-'+phase))
        match=[a==b for a,b in zip(left,right,strict=True)]
        require(len(match)==n,'record count')
        equal[phase]=sum(match)
    return dict(reference=[name,m],equal=equal,selected=model['selected_baseline'],
                threshold=model['threshold'],cpu=a['cpu'],cold_cpu=cost['cpu'],tick=model['confirmed_tick'])


def verify(root):
    decl=read(root/'declaration.json')
    require(decl['cases']=={k:list(v) for k,v in REF.items()} and decl['binary']==BINARY
            and decl['protocol']==sha(root/'protocol421.txt') and decl['source']==sha(root/'source.tar')
            and decl['previous']==sha(root.parent/'D419/manifest.json'),'provenance')
    return dict(stages={k:review(root,k) for k in REF},compatibility=compat_fixed.verify(root))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),allow_nan=False,indent=2,sort_keys=True))
