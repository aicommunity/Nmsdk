"""Audit of the two signed group displacements. Paired repeated presentations on declared tasks."""
import json
from pathlib import Path
import subprocess
import sys
from . import compat_displaced
from .compare_c16 import windows, groups
from .compare_packet_families import native
from .packet_project_reader import observation
from .packet_family_study import require, read, sha, sealed, training, check_run, digest
from .common_temporal_comparison import measure
from .fixed_layout import layout
from .waveforms_c30 import verify as signals

M='D-displaced'


def group(pos,n):
    # For -1/4 this puts one contact to the left and three at the origin.
    # Python floor division differs from the signed C++ decomposition.
    j,k=divmod(4*pos+n,4)
    require(1<j and j+int(k!=0)<=512,'contact range')
    return [j]*(4-k)+[j+1]*k


def arrangement(q):
    if 'tip_quarters' not in q:return layout(q)
    require(q['resistance']==344000000 and q['site']>2 and q['site']+2<q['length']<512,
            'nominal and original placement')
    a=group(q['length'],q['tip_quarters'])
    b=group(q['site'],q['middle_quarters'])
    require(max(b)<min(a),'order')
    return max(a),[1]*4+b+a


def repeated(folder,tmp,task='C30'):
    require(task in ('C27','C30') and task==folder.name and
            sealed(folder)==sealed(folder.parent.parent/task),'repeat task')
    q,rows=native(folder,M)
    require(len(rows)==33 and q['training_windows']==51 and not q['error'],'admission')
    length,contacts=arrangement(q['request'])
    level=q['model']['threshold']
    b=[length,level,*contacts]
    raw=''.join(' '.join(map(str,row))+'\n' for row in [b,*[v['ticks'] for v in rows]])
    values=subprocess.check_output([tmp/'replay_fixed'],text=True,input=raw,timeout=240)
    free=[]
    for z,line in zip(rows,values.splitlines(),strict=True):
        first,peak=line.split()
        require(int(first)==(z['spikes'] or [-1])[0],'first crossing')
        if not z['spikes']:require(abs(float(peak)-z['peak'])<1e-10,'silent response')
        free.append(float(peak))
    pos,=[i for i,z in enumerate(rows) if z['kind']=='target']
    neg=[i for i in range(len(rows)) if i!=pos]
    i=max(neg,key=free.__getitem__)
    require(abs(free[pos]-q['model']['late_max'])<1e-10,'target peak')
    fp=[rows[j]['ticks'] for j in neg if rows[j]['spikes']]
    q.update(observed=33,threshold=level,cold=True,onsets=rows[pos]['spikes'],contacts=contacts,
             latency_ms=[(t-520)/20 for t in rows[pos]['spikes']],fp_inputs=fp,fp=len(fp),
             false_by_group=groups(rows),free_negative_input=rows[i]['ticks'],
             free_target=free[pos],free_negative=free[i],threshold_gap=free[pos]-free[i],
             minimum_percent=100*(1-free[i]/level),target_percent=100*(free[pos]/level-1))
    first=folder.parent.parent/task
    comparison={}
    for m in read(first/'experiment.json')['methods']:
        f=read(first/m/'training.json')
        if f['error']:
            comparison[m]=dict(error=f['error'])
            continue
        r=read(first/m/'result.json')
        require(r['cold_equal'] and r['complete'] and r['admission']==digest(f['proof']),'first result')
        changed=[]
        for a,b in zip(r['classified'],rows,strict=True):
            require(list(b['ticks'])==a['ticks'] and a['kind']==b['kind'],'identical inputs')
            if a['spikes']!=b['spikes']:changed.append([a['ticks'],a['spikes'],b['spikes']])
        comparison[m]=dict(false=r['false_positives'],onsets=r['target']['spikes'],
            decisions=sum(bool(x)!=bool(y) for t,x,y in changed),changed=changed)
    q['comparison']=comparison
    return q


def review(root,tmp,name):
    folder=root/name
    require(sealed(folder)==sealed(root.parent/name),'panel')
    x=read(folder/'experiment.json')
    require(x['binary']==compat_displaced.BINARY and x['methods']==[M],'release')
    p=read(folder/M/(M+'-train.json'))
    require(p==dict(read(root.parent/name/'D-S/D-S-train.json'),baseline=18,binary=x['binary']),'training')
    require(read(folder/'prediction.json')=={M:read(root/'forecast.json')[name]},'forecast')
    if name=='C30':return repeated(folder,tmp)
    a=read(folder/M/'training.json')
    q=training(folder,M)
    require(digest(q)==digest({k:v for k,v in a.items() if k!='released'}),'measurement')
    require(not list((folder/M).glob(M+'-part*')) and not (folder/M/'result.json').exists(),'prior test')
    if name=='C16':
        require('released' not in a and a['error']=='packet_training_gap' and a['windows']==2
                and not (folder/M/(M+'-cold.json')).exists(),'failure')
        return dict(pair=a['pair'],windows=2,cpu=a['cpu'],error=a['error'])
    target,job,usage,_=check_run(folder,M,'cold',a)
    rows,model,_,graph=observation(target,job)
    z=measure(rows[0],sealed(folder)[1].target,graph,model['threshold'])
    require(model==json.loads(a['model']) and graph==a['proof']['graph'] and len(rows)==1
            and z['spikes']==[model['confirmed_tick']],'cold')
    _,contacts=arrangement(model['request'])
    r=dict(model=model,contacts=contacts,cpu=a['cpu'],cold_cpu=usage['cpu'],graph=graph,
           windows=a['windows']+1,onsets=z['spikes'])
    if name=='C29':
        old=root.parent/'D421/C29/D-fixed'
        for phase,n in [('train',51),('cold',1)]:
            v=[x==y for x,y in zip(windows(old/('D-fixed-'+phase)),
                                   windows(folder/M/(M+'-'+phase)),strict=True)]
            require(len(v)==n and all(v),'changed fallback')
            r['equal_'+phase]=sum(v)
    return r


def verify(root,tmp):
    d=read(root/'declaration.json')
    require(d['protocol']==sha(root/'protocol424.txt') and d['binary']==compat_displaced.BINARY
            and d['audit']==sha(root.parent/'D423/manifest.json') and d['source']==sha(root/'source.tar')
            and d['forecast']==sha(root/'forecast.json') and d['cases']==['C16','C27','C29','C30']
            and d['tests']==['C30'],'protocol')
    for f,h in d['reader'].items():require(sha(root/'reader_source'/f)==h,'changed reader')
    return dict(cases={k:review(root,tmp,k) for k in d['cases']},
                compatibility=compat_displaced.verify(root),signals=signals(root.parent/'C30'))


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
