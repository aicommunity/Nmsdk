"""Evaluate placement quantisation and one fixed stem coefficient without test inputs."""
from pathlib import Path
import json
import subprocess
import sys
from .compare_placement import run
from .fixed_active_segment import fixed
from .packet_family_study import require,read,sha
from .common_temporal_allocation import training_controls

NAMES=['S25/S25-N']+['C'+str(i) for i in range(16,34) if i!=28]


def stem(base,tmp,ref):
    gains=ref['tasks']['C33']['A']
    values=[gains['nominal']['constants'],gains['constants']]
    require(values[0][1]==values[1][1] and values[0][0]!=values[1][0],'one coefficient')
    rows={}
    for task in NAMES:
        f=base/task/'A-S/A-S-train.json'
        job=read(f)
        require(not job['inputs'] and not job['model'] and job['train'] and
                len(job['calibration'])==16,'training only')
        t=job['target']
        a,b=[fixed(tmp,c,t,job['calibration']) for c in values]
        if task in ('C32','C33'):
            old=ref['tasks'][task]['A'].copy()
            if task=='C33':require(old.pop('nominal')==a,'nominal')
            require(b==old,'A368')
        rows[task]=dict(job=sha(f),target=t,nominal=a,transfer=b)
    paired=lambda p:[k for k,q in rows.items() if p(q['nominal'],q['transfer'])]
    return dict(rows=rows,lost=paired(lambda a,b:'threshold' in a and 'threshold' not in b),
                gained=paired(lambda a,b:'threshold' not in a and 'threshold' in b),
                same=paired(lambda a,b:'threshold' in a and a.get('threshold')==b.get('threshold')
                             and a['links']==b['links']))


def measure(tmp,s,e,tip,mid,rows,expected=None):
    raw=run(tmp/'share_pair',[[s,e,tip,mid],*rows])
    peaks=[float(a.split()[1]) for a in raw]
    ticks=[int(a.split()[0]) for a in raw]
    require(len(peaks)==8 and ticks[0]>=520,'target')
    early=float(raw[0].split()[2])
    if expected is not None:
        sites=[1]*4+[s]*(4-mid)+[s+1]*mid+[e]*(4-tip)+[e+1]*tip
        trace=run(tmp/'replay_fixed',[[max(sites),.99,*sites],*rows])
        for z,h in zip(trace,peaks,strict=True):
            require(abs(float(z.split()[1])-h)<1.e-10,'integer endpoint')
    lower=[early,*peaks[1:]]
    low=max(lower)
    gap=peaks[0]-low
    if expected is not None:require(abs(expected['gap']-gap)<1e-10,'D441 match')
    return dict(ticks=ticks,peaks=peaks,early=early,limiter=lower.index(low),gap=gap,
                residual=[peaks[1]-peaks[3],peaks[4]-peaks[2]])


def compare(base,tmp):
    f=base/'D441/summary.json'
    ref=read(f)
    out={}
    for k,item in ref['tasks'].items():
        job=base/k/'D-S/D-S-train.json'
        require(item['job']==sha(job),'training data')
        t=read(job)['target']
        rows=[t,*[q.ticks for q in training_controls(t)]]
        d=item['D']
        _,_,s,e=d['geometry']
        tip,mid,_=d['placement']
        out[k]=dict(initial=measure(tmp,s,e,0,0,rows,d['initial']),
                    integer=measure(tmp,s,e,tip,mid,rows,d['training']),
                    fractional=measure(tmp,s,e,*d['estimate'],rows))
    return dict(prior=sha(f),D=out,A=stem(base,tmp,ref))


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
