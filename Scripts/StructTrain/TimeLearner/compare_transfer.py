"""Known C17 and C28, diagnostic repeats only. Never pool these with C28."""
import json
from pathlib import Path
import subprocess
import sys
from . import compat_transfer, guard_c20
from .packet_family_study import require, read, sha, sealed
from .compare_packet_families import native
from .compare_c16 import pair_ticks,groups
from .compare_c16r import changed
from .paired_reserve import distances

M='D-transfer'
NODES={M:11}


def prior(root,k):
    folder=root/k
    decl=read(root/'declaration.json')
    require(decl['binary']==compat_transfer.BINARY and decl['protocol']==sha(root/'protocol400.txt')
            and decl['source']==sha(root/'source.tar'),'protocol')
    old=root.parent/k
    trained=read(folder/M/(M+'-train.json'))
    require(sealed(folder)==sealed(old) and
            trained==dict(read(old/'D-S/D-S-train.json'),baseline=14,binary=decl['binary'])
            and not trained['inputs'] and not trained['model'] and trained['train'],'preassigned')
    pred=read(folder/'prediction.json')
    require(pred=={M:decl['cases'][k]},'forecast')
    return old


def rejected(root):
    prior(root,'C17')
    r,rows=native(root/'C17',M)
    require(not rows and r['training_windows']==2 and r['error']=='packet_training_gap'
            and r['pair']['control']==(20,72,422,520),'C17 stage')
    r['peaks']=pair_ticks(root/'C17'/M/(M+'-train'),r['pair'])
    return r


def full(root,tools):
    old=prior(root,'C28')
    folder=root/'C28'
    r,rows=native(folder,M)
    require(len(rows)==33 and r['training_windows']==51,'not admitted')
    rows=[dict(z,ticks=list(z['ticks'])) for z in rows]
    ref=read(old/'summary.json')
    require(read(folder/M/'training.json')['released']>=max(
        read(old/m/'training.json').get('released',0) for m in ref['results']),'premature repeat')
    r['guard']=guard_c20.verify(folder,M,NODES)
    q=r['request']
    level=r['model']['threshold']
    header=[q[k] for k in ('site','length','direction','moved')]+[level]
    items=[*rows,r['guard']]
    raw=''.join(' '.join(map(str,v))+'\n' for v in [header,*[x['ticks'] for x in items]])
    calc=subprocess.check_output([tools/'replay_transfer'],input=raw,text=True,timeout=240)
    free=[]
    for x,line in zip(items,calc.splitlines(),strict=True):
        tick,peak,k=line.split()
        require(int(tick)==(x['spikes'] or [-1])[0],'first crossing')
        if not x['spikes']:require(abs(x['peak']-float(peak))<1e-10,'silent peak')
        free.append(float(peak))
    target,=[z for z in rows if z['kind']=='target']
    r.update(fp_inputs=[z['ticks'] for z in rows if z['kind']!='target' and z['spikes']],
             false_by_group=groups(rows),onsets=target['spikes'],free=free)
    if not r['fp_inputs'] and len(r['onsets'])==1 and r['onsets'][0]>=520:
        r['distances']=distances(folder,M,[z['ticks'] for z in rows])
    comparisons={}
    for m in ('D-S','D-RC','D-full','D-staged','A-coupled'):
        before=ref['results'][m]
        if not before['admitted']:
            comparisons[m]=dict(error=before['error'])
            continue
        prev=read(old/m/'result.json')
        require(prev['complete'] and prev['cold_equal'] and prev['protocol']==ref['design']
                and prev['false_positives']==before['fp'],'old score')
        comparisons[m]=changed(prev['classified'],rows)
    return dict(result=r,changes=comparisons)


if __name__=='__main__':
    root,tools=map(Path,sys.argv[1:])
    print(json.dumps(dict(C17=rejected(root),C28=full(root,tools),legacy=compat_transfer.verify(root)),
                     allow_nan=False,indent=2,sort_keys=True))
