"""D373/A302. Physical models with fixed nominal parameters, per-task comparisons.
Do not pool different training rules. An already known task is marked by method.
"""
from pathlib import Path
import json
import sys
from .whole_cost import fields
from .packet_family_study import require, read, digest
from .common_cohort import compare_pairs
from .first_attempts import NAMES


def one(base,task,path,m,protocol):
    f=base/path
    b=f/m
    exp=read(f/'experiment.json')
    r=read(b/'result.json')
    q=read(b/'training.json')
    job=read(b/(m+'-train.json'))
    require(exp['design']==r['protocol']==protocol['design'] and exp['sealed']==protocol['sealed']
            and r['complete'] and r['cold_equal'] and r['admission']==digest(q['proof'])
            and not q['error'] and q['windows']==51 and job['train'] and not job['model']
            and job['binary']==exp['binary'] and not job['inputs'],'not a matched fit')
    model=json.loads(q['model'])
    shape=fields(m,model)
    require(shape['non_nominal']==0 and shape['form'] in ('split','branch','chains'),'nominal components')
    target=model['late_max']
    level=model['threshold']
    hits=r['target']['spikes']
    rows=r['classified']
    require(len(hits)==1 and hits[0]>=520 and len(rows)==33 and
            [x['ticks'] for x in rows if x['kind']=='target']==[job['target']],'target')
    errors={tuple(x['ticks']):bool(x['spikes']) for x in rows if x['kind']!='target'}
    require(len(errors)==32 and sum(errors.values())==r['false_positives'],'panel')
    low=max(x['peak'] for x in rows if x['kind']!='target')
    cost=round(q['cpu']*1e6)+sum(round(x['cpu']*1e6) for x in r['costs'])
    record=dict(folder=path,method=m,repeated=path!=('S25/S25-N' if task=='S25-N' else task),
            graph=r['graph'],threshold=level,target=target,highest_negative=low,
            target_reserve=(target-level)/target,negative_reserve=(level-low)/target,
            cpu_us=cost,latency_ms=(hits[0]-520)/20,shape=shape)
    return record,dict(admit=True,hit=True,onset=hits[0],cpu_us=cost,errors=errors)


def paired(base):
    results={}
    for task in NAMES[:NAMES.index('C26')+1]:
        f='S25/S25-N' if task=='S25-N' else task
        candidates=[(f,'D-S'),(f,'D-split'),('D341/'+task,'D-split')]
        available=[(p,m) for p,m in candidates if (base/p/m/'result.json').is_file()]
        if not available:continue
        (p,m),=available
        protocol=read(base/f/'experiment.json')
        d,x=one(base,task,p,m,protocol)
        u,k=('C25R','A-coupled') if task=='C25' else (f,'A-S')
        if task=='C25':require(read(base/f/'A-S/training.json')['error'],'structural refusal')
        a,y=one(base,task,u,k,protocol)
        decisions=compare_pairs({task:x},{task:y})['decisions']
        results[task]=dict(D=d,A=a,decisions=decisions,both_first=not(d['repeated'] or a['repeated']))
    require(set(results)=={'S25-N','C21','C22','C23','C25'},'unexpected coverage')
    return results


if __name__=='__main__':
    print(json.dumps(paired(Path(sys.argv[1])),sort_keys=True,allow_nan=False,indent=2))
