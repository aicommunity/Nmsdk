"""Audit rule selection, transfer of configuration, and the sole C19 retest."""
import json
from pathlib import Path
import subprocess
import sys
from . import compat430
from .policy430 import CASES, BINARY, SOURCES, prediction
from .packet_family_study import require, observation, sha, read, sealed, training, check_run, digest
from .common_temporal_comparison import measure
from .compare_c16 import windows, groups
from .compare_packet_families import native
from .fixed_layout import arguments
from .threshold_tolerance import limits


def repeat(folder,tmp,m):
    q,rows=native(folder,m)
    model=q['model']
    level=model['threshold']
    header=arguments(q['request'],level)
    text=''.join(' '.join(map(str,row))+'\n' for row in [header,*[v['ticks'] for v in rows]])
    free=subprocess.check_output([tmp/'replay_fixed'],text=True,input=text,timeout=240)
    negative=[]
    for z,line in zip(rows,free.splitlines(),strict=True):
        first,peak=line.split()
        require(int(first)==(z['spikes'] or [-1])[0],'first crossing')
        peak=float(peak)
        if not z['spikes']:require(abs(peak-z['peak'])<1e-10,'silent peak')
        if z['kind']=='target':
            require(abs(peak-model['late_max'])<1e-10,'target peak')
        else:
            negative.append((peak,z['ticks']))
    require(len(negative)==32 and len(rows)==33,'panel')
    t,=[z for z in rows if z['kind']=='target']
    worst,limiter=max(negative)
    q.update(fp=sum(x>=level for x,_ in negative),limiter=limiter,free_negative=worst,
             tolerance=limits(model['late_max'],model['early_max'],worst,level),
             false_by_group=groups(rows),onsets=t['spikes'],contacts=header[2:],comparison={})
    first=folder.parent.parent/'C19'
    for k in read(first/'experiment.json')['methods']:
        f=read(first/k/'training.json')
        if f['error']:
            require(not (first/k/'result.json').exists(),'failure')
            q['comparison'][k]=dict(error=f['error'])
            continue
        r=read(first/k/'result.json')
        require(r['cold_equal'] and r['complete'] and r['admission']==digest(f['proof'])
                and r['protocol']==sealed(folder)[0]['design'],'prior experiment')
        changed=[]
        for a,b in zip(r['classified'],rows,strict=True):
            require(a['ticks']==list(b['ticks']) and a['kind']==b['kind'],'inputs')
            if a['spikes']!=b['spikes']:changed.append([a['ticks'],a['spikes'],b['spikes']])
        q['comparison'][k]=dict(onsets=r['target']['spikes'],fp=r['false_positives'],changed=changed,
                                decisions=sum(bool(x)!=bool(y) for _,x,y in changed))
    return q


def verify_case(root,k,m,tmp):
    folder=root/k
    x=read(folder/'experiment.json')
    require(x['binary']==BINARY and x['methods']==CASES[k] and
            sealed(folder)==sealed(root.parent/k),'population')
    require(prediction(root.parent,k,m)==read(folder/'prediction.json')[m],'reference')
    if k=='C19':return repeat(folder,tmp,m)
    a=read(folder/m/'training.json')
    q=training(folder,m)
    require(digest(q)==digest({z:v for z,v in a.items() if z!='released'}),'measurement')
    require(not list((folder/m).glob(m+'-part*')) and not (folder/m/'result.json').exists(),'retest')
    if q['error']:
        require(k=='C24' and 'released' not in a and q['windows']==0 and
                not (folder/m/(m+'-cold.json')).exists(),'unexpected error')
        return dict(error=q['error'],windows=0,cpu=q['cpu'])
    target,job,usage,_=check_run(folder,m,'cold',a)
    rows,model,_,graph=observation(target,job)
    z=measure(rows[0],sealed(folder)[1].target,graph,model['threshold'])
    require(model==json.loads(a['model']) and graph==a['proof']['graph'] and len(rows)==1
            and z['spikes']==[model['confirmed_tick']],'cold')
    path=SOURCES[k,m]
    old=root.parent/path
    previous=json.loads(read(old/'training.json')['model'])
    require(previous['request']==model['request'] and previous['threshold']==model['threshold']
            and sealed(old.parent)==sealed(folder),'configuration')
    result=dict(model=model,source=path,train_cpu=q['cpu'],cold_cpu=usage['cpu'],graph=graph,
                windows=q['windows']+1,onsets=z['spikes'])
    for phase,n in [('train',51),('cold',1)]:
        v=[x==y for x,y in zip(windows(old/(old.name+'-'+phase)),
                               windows(folder/m/(m+'-'+phase)),strict=True)]
        require(len(v)==n,'recordings')
        result['equal_'+phase]=sum(v)
    return result


def verify(root,tmp):
    d=read(root/'declaration.json')
    require(d['protocol']==sha(root/'protocol430.txt') and d['binary']==BINARY
            and d['source']==sha(root/'source.tar') and d['cases']==CASES and d['tests']==['C19'],'plan')
    for f,h in d['reader'].items():require(sha(root/'reader_source'/f)==h,'reader '+f)
    return dict(cases={k:{m:verify_case(root,k,m,tmp) for m in methods} for k,methods in CASES.items()},
                compatibility=compat430.verify(root))


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
