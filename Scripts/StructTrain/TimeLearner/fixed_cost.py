"""Audit one observation of each actual decision path before calibration."""
from pathlib import Path
import json
import sys
from .packet_family_study import require, read
from .staged_cost import account


def fixed(file,pred):
    rows=[]
    for line in file.read_text().splitlines():
        stage,n,cpu,obs=line.split(' ',3)
        rows.append(dict(mode=int(stage),steps=int(n),cpu_s=float(cpu),result=obs))
    modes=[r['mode'] for r in rows]
    require(modes in ([9],[9,18],[9,17],[9,14],[9,14,16]) and
            all(r['steps']==0 and 0<=r['cpu_s']<240 for r in rows),'path and time')
    if 'selected' in pred:require(modes[-1]==pred['selected'],'selected mode')
    if modes==[9,17]:require(pred['refused']=='packet_fixed_geometry','configuration')
    if modes==[9,14,16]:
        require(rows[1]['result']=='refused empty transfer interval','joint transition')
    for r,ref in [(rows[0],pred['first']),(rows[-1],pred)]:
        if 'training' not in ref:
            require(r['result']=='refused '+ref['refused'],'expected refusal')
            continue
        a=list(map(float,r['result'].split()))
        b=list(map(float,ref['training'].split()))
        require(len(a)==len(b)==3 and max(abs(i-j) for i,j in zip(a,b))<1e-12,'fit mismatch')
    return dict(observed=rows,total_cpu_s=round(sum(x['cpu_s'] for x in rows),6))


def verify(folder):
    pred=read(folder/'prediction.json')
    return dict(staged=account(folder/'profile/staged.cost',pred['D-staged']),
                fixed=fixed(folder/'profile/fixed.cost',pred['D-displaced' if 'D-displaced' in pred else 'D-fixed']))


if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True,allow_nan=False,indent=2))
