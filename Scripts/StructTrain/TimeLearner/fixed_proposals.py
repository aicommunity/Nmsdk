"""Audit drift of the six initial methods between S25-N and C26."""
from pathlib import Path
import json
import subprocess
import sys
from .first_attempts import BASE, NAMES
from .packet_family_study import require, read, sha


def vector(method,record):
    q=record['stability']
    z=record['request']
    values=[q[k] for k in ('initial_low','initial_high','low','high','limiter','proposals')]
    values.append(record.get('edits',0))
    if method[0]=='A':
        return values+z.get('delays',z.get('unit_links'))+z.get('synapse_ohms',[86e6]*4)+[z['gain'],z['turn_on']]
    return values+[z['site'],z['length'],z.get('tip',0),z.get('middle_contacts',2),z['resistance'],
                   z.get('shared_resistance',86e6),z['middle_scale'],z['distal_scale']]


def compare(base,tmp):
    specs={}
    targets=[]
    for task in NAMES[:NAMES.index('C26')+1]:
        path=base/('S25/S25-N' if task=='S25-N' else task)
        exp=read(path/'experiment.json')
        decl=read(path/'declaration.json') if (path/'declaration.json').exists() else read(path/'sealed/allocation.json')['declaration']
        require(not decl['known_target'] and decl['binary']==exp['binary'],'wrong series')
        fixed=None
        for m in BASE:
            job=read(path/m/(m+'-train.json'))
            require(job['binary']==exp['binary'] and job['train'] and not job['model']
                    and not job['inputs'],'not original training')
            if fixed is None:fixed=job['target']
            require(fixed==job['target'],'different task')
            specs[task,m]=path/m/'training.json'
        targets.append(' '.join(map(str,[task,*fixed])))
    log=subprocess.check_output([tmp/'fixed_proposals'],input='\n'.join(targets)+'\n',text=True,timeout=900)
    results={}
    for line in log.splitlines():
        task,m,kind,tail=line.split(' ',3)
        f=specs.pop((task,m))
        fit=read(f)
        row=dict(fit=sha(f),error=fit['error'],windows=fit['windows'])
        if kind=='error':
            require(tail==fit['error'] and fit['windows']==0,'construction '+task+' '+m)
            row.update(match='construction error')
        else:
            require(kind=='values','format')
            fail=bool(fit['error'])
            original=fit['evidence'] if fail else json.loads(fit['model'])
            obs=vector(m,original)
            new=list(map(float,tail.split()))
            require(len(obs)==len(new),'vector length')
            err=max(abs(x-y) for x,y in zip(new,obs))
            require(err<1e-12,'different training proposal '+task+' '+m+' '+repr((obs,new)))
            require((new[3]-new[2]<=8e-10)==fail,'changed separation')
            row.update(match='training pair' if fail else 'fit',max_difference=err,
                       settings=new[7:],limiter=int(new[4]),proposals=int(new[5]))
        results.setdefault(task,{})[m]=row
    require(not specs,'incomplete reconstruction')
    return results


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
