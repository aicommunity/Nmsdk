"""Evaluate the close-pair construction and the joint stem history once."""
import json
from pathlib import Path
import subprocess
import sys
from .packet_family_study import require, read, sha


def run(cmd,rows):
    raw=''.join(' '.join(map(str,row))+'\n' for row in rows)
    result=subprocess.check_output([cmd],input=raw,text=True,timeout=500)
    return [line.split() for line in result.splitlines()]


def read_region(row):
    require(len(row)==2*int(row[0])+1,'polygon')
    pairs=list(zip(map(float,row[1::2]),map(float,row[2::2]),strict=True))
    if not pairs:return dict(points=[])
    bounds=[[min(z),max(z)] for z in zip(*pairs)]
    return dict(points=pairs,gain=bounds[0],turn_on=bounds[1])


def compare(base,tmp):
    folder=base/'C32'
    job=read(folder/'D-S/D-S-train.json')
    t=job['target']
    require(job['train'] and not job['model'] and not job['inputs'] and
            len(job['calibration'])==16 and t[2]-t[1]<=60,'inputs')
    d=dict(history=[])
    for k,*v in run(tmp/'close_capacity',[t,*job['calibration']]):
        if k=='iteration':
            step,x,y,j,gap=v
            require(int(step)==len(d['history']) and abs(float(x)-1)<=.02 and abs(float(y)-1)<=.04,'iterate')
            d['history'].append(dict(middle=float(x),distal=float(y),limiter=int(j),gap=float(gap)))
        elif k in ('training','calibration'):
            lo,hi,j=v
            d[k]=dict(low=float(lo),high=float(hi),limiter=int(j),gap=float(hi)-float(lo))
        elif k=='geometry':d[k]=list(map(int,v))
        elif k=='accepted':d[k]=float(v[0])
        else:
            require(k=='refused','step')
            d[k]=' '.join(v)
    require(1<=len(d['history'])<=12,'budget')
    if 'accepted' in d:
        q=d['calibration']
        require(abs((q['low']+q['high'])/2-d['accepted'])<1e-12 and q['gap']>8e-10,'admission')
    paths=[base/'D430/C20/A-policy/training.json',folder/'A-policy/training.json']
    params=[]
    for f in paths:
        x=read(f)
        model=json.loads(x['model'])
        require(model['policy_source']==7 and not x['error'] and x['windows']==51,'record')
        spec=model['request']
        params.append([*spec['center'],spec['gain'],spec['turn_on']])
    a=dict(models=[sha(f) for f in paths])
    for k,*v in run(tmp/'common_prefix_region',params):
        if k in ('task0','task1','joint'):a[k]=read_region(v)
        elif k=='common':a[k]=list(map(float,v))
        else:a[k]=list(map(int,v))
    require(bool(a['joint']['points'])==('common' in a)==('empty' not in a),'overlap')
    return dict(D=d,A=a,task=sha(folder/'D-S/D-S-train.json'))


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
