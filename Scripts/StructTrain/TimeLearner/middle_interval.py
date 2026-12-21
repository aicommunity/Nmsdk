"""D449 and A376. Keep the end split symmetric. Local linearisation only."""
from pathlib import Path
import math
import json
import subprocess
import sys


def run(cmd,rows):
    raw=''.join(' '.join(map(str,row))+'\n' for row in rows)
    return subprocess.check_output([cmd],input=raw,text=True,timeout=240).splitlines()


def interval(lines,m):
    (tick,peak,slope),*other=lines
    assert len(other)==8 and tick>=520 and 0<=m<=8
    lower,upper=-1.,9.
    low_id=high_id=None
    for i,(_,a,b) in enumerate(other):
        gap=peak-a-8e-10
        deriv=slope-b
        if not deriv:
            if gap<=0:lower=9.
        else:
            bound=m-gap/deriv
            if deriv>0 and bound>lower:lower,low_id=bound,i
            if deriv<0 and bound<upper:upper,high_id=bound,i
    lo=max(0,math.floor(lower)+1)
    hi=min(8,math.ceil(upper)-1)
    return dict(lower=max(0,lower),upper=min(8,upper),low_id=low_id,high_id=high_id,
                count=max(0,1+hi-lo),single=lo if lo==hi else None)


def tangent(tmp,q):
    mid=q['fractional']['middle']
    site,end=q['site'],q['length']
    assert q['actual']['tip']==4
    def measure(x):
        rows=run(tmp/'share_pair',[[site,end,2,x/2],*q['panel']])
        peaks=[float(a.split()[1]) for a in rows]
        early=float(rows[0].split()[2])
        return dict(mid=x,gap=peaks[0]-max([early,*peaks[1:]]),peaks=peaks,early=early)
    lines=[(int(t),float(a),float(b)) for t,a,b in
           (v.split() for v in run(tmp/'middle_tangent',[[site,end,mid],q['target']]))]
    point=measure(mid)
    original=measure(q['actual']['middle'])
    assert abs(original['gap']-q['actual']['gap'])<1e-12
    a=[point['peaks'][0],point['early'],*point['peaks'][1:]]
    assert max(abs(p-x[1]) for p,x in zip(a,lines,strict=True))<1e-12
    bounds=interval(lines,mid)
    out=dict(estimate=mid,point=point,actual=original,lines=lines,interval=bounds)
    n=bounds['single']
    if n is not None and n!=original['mid']:out['candidate']=measure(n)
    return out


def potential(tmp,ref,targets):
    raw=run(tmp/'potential_swap',[[2.1598832842500046,.019279869369902336],*targets])
    assert len(raw)==4
    data={}
    for i,k in enumerate(['C33','C34']):
        a=ref[k]
        rows=[]
        for j in [0,1]:
            x=raw[2*i+j].split()
            rows.append(dict(rise=list(map(int,x[:4])),fall=list(map(int,x[4:8])),
                             initial=list(map(float,x[8:]))))
        orig,other=rows
        assert all(orig[z]==a['original'][z] for z in orig)
        assert other['initial']==orig['initial'][:3]+[a['swapped']['initial'][3]]
        data[k]=dict(partial=other,rise_equal=other['rise']==a['swapped']['rise'],
                     fall_equal=other['fall']==a['swapped']['fall'])
    return data


def compare(base,tmp):
    q=json.loads((base/'D448/summary.json').read_bytes())
    d={k:tangent(tmp,r) for k,r in q['D'].items()}
    targets=[q['D'][k]['target'] for k in ('C33','C34')]
    return dict(D=d,A=potential(tmp,q['A']['rows'],targets))


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
