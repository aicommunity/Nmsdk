"""Audit one-pass kernel times against preregistered fits. Elapsed times are observations."""
from pathlib import Path
import json
import sys
from .packet_family_study import require, read


def account(file,pred):
    rows=[]
    for line in file.read_text().splitlines():
        stage,n,cpu,obs=line.split(' ',3)
        rows.append(dict(mode=int(stage),steps=int(n),cpu_s=float(cpu),result=obs))
    expected={9:[9],0:[9,0],12:[9,0,12]}[pred['selected']]
    require([x['mode'] for x in rows]==expected and rows[0]['steps']==0 and
            all(r['steps']==pred['steps'] for r in rows[1:]) and
            all(0<=r['cpu_s']<240 for r in rows),'path and time')
    if len(rows)==3:
        require(rows[1]['result']=='refused branch projection budget' and
                rows[1]['steps']==14,'wrong fallback')
    for r,ref in [(rows[0],pred['first']),(rows[-1],pred)]:
        if 'training' in ref:
            a=list(map(float,r['result'].split()))
            b=list(map(float,ref['training'].split()))
            require(len(a)==len(b)==3 and max(abs(i-j) for i,j in zip(a,b))<1e-12,'fit mismatch')
        else:
            require(r['result']=='refused '+ref['refused'],'expected refusal')
    return dict(observed=rows,total_cpu_s=round(sum(x['cpu_s'] for x in rows),6),
                prior_cpu_s=round(sum(x['cpu_s'] for x in rows[:-1]),6))


def verify(folder):
    records={}
    for task in ('C16','C18','C23','C28'):
        base=folder if task=='C28' else folder.parent/'D395'/task
        pred=read(base/'prediction.json')['D-staged']
        records[task]=account(folder/'profile'/(task+'.cost'),pred)
    return records


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,allow_nan=False,indent=2))
