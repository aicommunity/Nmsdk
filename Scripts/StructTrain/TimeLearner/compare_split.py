"""D341-D343. Matched replays of a structural rule on known tasks."""
from pathlib import Path
import json
import subprocess
import sys
from .compare_c16 import groups
from .compare_c17 import check_prediction
from .compare_packet_families import native
from .compare_packet_restricted import table
from .packet_family_study import require, read, sha, sealed
from .predict_split import METHOD, forecast


def replay(folder,task,tmp):
    root=folder/task
    c,d,_=sealed(root)
    parent=folder.parent/task
    if task in ('S25-N','C15'):
        parent=folder.parent/'S25'/task
        archive=parent.parent
        source=read(archive/'summary.json')[task]
    else:
        archive=folder.parent/('C21R' if task=='C21' else task)
        source=read(archive/'summary.json')
    prot=read(root/'protocol.json')
    config=read(root/'experiment.json')
    old=parent if parent==folder.parent/task else parent.parent
    require(prot['known_target'] and config['binary']==prot['binary'] and config['methods']==[METHOD]
            and prot['parent']==sha(old/'manifest.json') and
            prot['forecast']==sha(root/'prediction.json') and
            all(c[k]==prot[k]==config[k] for k in ('design','sealed')) and
            c==sealed(parent)[0] and source['design']==c['design'],'registered replay')
    pred=forecast(parent,tmp/'split_contacts')
    require(pred==read(root/'prediction.json'),'forecast changed')
    ref=pred[METHOD]
    r,rows=native(root,METHOD)
    check_prediction(ref,r)
    require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'different rows')
    free=measure_split(tmp,ref,r,rows)
    require(source['results']['D-S']['error']=='packet_training_gap','D-S reference')
    before=source['results']
    reference={}
    for m in before:
        b=before[m]
        if b['error']:
            require(b['fp'] is None,'unavailable error rate')
        else:
            require(b['observed']==33 and b['cold'] and b['fp']==len(b['fp_inputs']),'source results')
        reference[m]={k:b.get(k) for k in ('onsets','fp_inputs','threshold','threshold_gap','fp',
            'training_gap','latency_ms','cpu','error','training_windows','train_cpu','target_percent',
            'minimum_percent')}
        if 'pair' in b:reference[m]['training_gap']=b['pair']['gap']
    result=dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                split=r,prior=reference,reference_sha256=sha(archive/'summary.json'))
    return result,[[task,z['ticks'],z['kind'],z['spikes'],p] for z,p in zip(rows,free)]


def measure_split(tmp,ref,r,rows):
    h=r['model']['threshold']
    spec=ref['position']+' '+str(h)+'\n'
    values=spec+''.join(' '.join(map(str,z['ticks']))+'\n' for z in rows)
    out=subprocess.check_output([tmp/'split_contacts','test'],input=values,text=True,timeout=240)
    require(len(out.splitlines())==len(rows)==33,'test length')
    free=[]
    for z,line in zip(rows,out.splitlines()):
        tick,peak=line.split()
        require(int(tick)==(z['spikes'] or [-1])[0],'first crossing')
        if not z['spikes']:require(abs(float(peak)-z['peak'])<1e-10,'silent peak')
        free.append(float(peak))
    pos,=[i for i,z in enumerate(rows) if z['kind']=='target']
    neg=[i for i in range(len(rows)) if i!=pos]
    i=max(neg,key=free.__getitem__)
    require(abs(free[pos]-r['model']['late_max'])<1e-10,'target peak')
    r.update(observed=33,threshold=h,cold=True,onsets=rows[pos]['spikes'],
             latency_ms=[(t-520)/20 for t in rows[pos]['spikes']],
             fp_inputs=[rows[k]['ticks'] for k in neg if rows[k]['spikes']],
             false_by_group=groups(rows),free_negative_input=rows[i]['ticks'],
             free_target=free[pos],free_negative=free[i],threshold_gap=free[pos]-free[i],
             minimum_percent=100*(1-free[i]/h),target_percent=100*(free[pos]/h-1))
    r['fp']=len(r['fp_inputs'])
    r['training_gap']=r['model']['stability']['high']-r['model']['stability']['low']
    return free


def compare(folder,tmp):
    panels={}
    cases=[]
    columns='training_windows error onsets latency_ms fp threshold training_gap threshold_gap target_percent minimum_percent train_cpu cpu'.split()
    output=[]
    for name in ('C15','S25-N','C21','C22'):
        q,rows=replay(folder,name,tmp)
        panels[name]=q
        cases.extend(rows)
        for method,r in [*q['prior'].items(),(METHOD,q['split'])]:
            output.append([name,method,*[r.get(k) for k in columns]])
    table(output,tmp/'comparison.csv',['task','method',*columns])
    table(cases,tmp/'pairs.csv',['task','ticks','group','spikes','free_peak'])
    return panels


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
