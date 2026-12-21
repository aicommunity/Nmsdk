"""First-crossing tolerance at the actual threshold, matched by target."""
from pathlib import Path
from statistics import median
import csv
import json
import sys
from .packet_family_study import require,read,digest,sha
from .threshold_origin import replay
from .first_attempts import BASE, NAMES
from .whole_cost import fields
from .compare_c16 import groups

METHODS=BASE+('D-staged','A-coupled','D-fixed','D-displaced','D-policy','A-policy','D-capacity','D-eighths')
PAIRS=[('D-S','D-RC'),('D-RC','D-full'),('D-RC','D-staged'),('D-full','D-staged'),
       ('A-S','A-RC'),('A-S','A-full'),('A-RC','A-full'),('A-S','A-coupled'),
       ('D-S','A-S'),('D-RC','A-RC'),('D-full','A-full'),('D-staged','A-coupled'),
       ('D-fixed','A-coupled'),('D-displaced','A-coupled'),('D-displaced','D-RC'),
       ('D-displaced','D-staged'),
       ('D-policy','A-policy'),('D-S','D-policy'),('D-RC','D-policy'),('D-full','D-policy'),
       ('A-S','A-policy'),('A-RC','A-policy'),('A-full','A-policy')]


def limits(upper,early,negative,level):
    require(0<level<upper and early<level and negative>0,'unrecognised target')
    rise=(upper-level)/level*1e6
    fall=(level-max(early,negative))/level*1e6
    return dict(rise=rise,fall=fall,symmetric=min(rise,fall))


def process(folder,m,tmp,decl):
    f=folder/m
    fit=read(f/'training.json')
    if fit['error']:
        require('released' not in fit and not (f/'result.json').exists(),'failed model released')
        return dict(error=fit['error']),None
    model=json.loads(fit['model'])
    r=read(f/'result.json')
    require(fit['windows']==51 and r['complete'] and r['cold_equal'] and
            r['protocol']==decl['design'] and r['admission']==digest(fit['proof']),'admission')
    require(model['threshold']==fit['proof']['threshold'] and model['late_max']==fit['proof']['upper'],
            'calibrated values')
    level=model['threshold']
    rows=r['classified']
    groups(rows)
    t,=[z for z in rows if z['kind']=='target']
    require(len(t['spikes'])==1 and t['spikes'][0]>=520,'target')
    neg=[z for z in rows if z!=t]
    require(len(neg)==32 and sum(bool(z['spikes']) for z in neg)==r['false_positives'],'panel')
    values=[z['peak'] for z in neg]
    if r['false_positives']:
        peaks=replay(tmp,model['request'],None,level,rows,m)
        for z,(first,v) in zip(rows,peaks,strict=True):
            require(first==(z['spikes'] or [-1])[0],'first crossing')
            if not z['spikes']:require(abs(z['peak']-v)<1e-10,'silent maximum')
        values=[v for z,(_,v) in zip(rows,peaks,strict=True) if z!=t]
    worst=max(values)
    require((worst>=level)==bool(r['false_positives']),'crossing sign')
    index=values.index(worst)
    a=limits(model['late_max'],model['early_max'],worst,level)
    out=dict(**a,threshold=level,high=model['late_max'],early=model['early_max'],low=worst,
             limiter=neg[index]['ticks'],errors=r['false_positives'],onset=t['spikes'][0],
             non_nominal=fields(m,model)['non_nominal'],source=sha(f/'result.json'))
    return out,[(z['ticks'],z['kind']) for z in rows]


def compare(results,left,right):
    joint=[k for k,q in results.items() if all(m in q and 'error' not in q[m] for m in (left,right))]
    def delta(k,field):
        q=results[k]
        d=q[right][field]-q[left][field]
        return 0. if abs(d)<1.e-7 else d
    out=dict(joint=joint,errors=[k for k in joint if results[k][left]['errors'] or results[k][right]['errors']])
    for field in ('rise','fall','symmetric'):
        ds=[delta(k,field) for k in joint]
        out[field]=dict(gain=sum(d>0 for d in ds),loss=sum(d<0 for d in ds),equal=ds.count(0.),
                        delta=dict(zip(joint,ds)),median=median(ds) if ds else None)
    return out


def evaluate(base,tmp,names):
    rows={}
    for task in names:
        folder=base/('S25/S25-N' if task=='S25-N' else task)
        exp=read(folder/'experiment.json')
        decl=read(folder/'sealed/allocation.json')['declaration']
        require(decl.get('close_pair',False)==(task in ('C33','C34')),'conditional scope')
        require(decl['name']==task and not decl['known_target'] and not decl.get('require_middle',False)
                and exp['binary']==decl['binary'] and set(BASE).issubset(exp['methods']),'first attempt')
        rows[task]={}
        common=None
        for m in METHODS:
            if m not in exp['methods']:continue
            rows[task][m],panel=process(folder,m,tmp,exp)
            if panel is not None:
                if common is None:common=panel
                require(common==panel,'comparison inputs')
    columns=['threshold','non_nominal','rise','fall','symmetric','errors','onset','limiter','error']
    with (tmp/'tolerance.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['task','method',*columns])
        for name,group in rows.items():
            for m,a in group.items():writer.writerow([name,m,*[a.get(x) for x in columns]])
    return dict(rows=rows,pairs={b+' minus '+a:compare(rows,a,b) for a,b in PAIRS})


if __name__=='__main__':
    if sys.argv[3] in ('C33','C34'):
        # Conditional close-pair assignment. Never pool with the unrestricted series.
        PAIRS.extend([(m,'D-capacity') for m in ('D-S','D-RC','D-full','D-policy')])
        PAIRS.append(('D-capacity','A-policy'))
        tasks=[sys.argv[3]]
        if tasks==['C34']:
            PAIRS.extend([(m,'D-eighths') for m in ('D-S','D-RC','D-full','D-policy','D-capacity')])
            PAIRS.append(('D-eighths','A-policy'))
    elif sys.argv[3]=='C35':
        tasks=['C35']
    else:
        tasks=NAMES[:NAMES.index(sys.argv[3])+1]
    data=evaluate(Path(sys.argv[1]),Path(sys.argv[2]),tasks)
    print(json.dumps(data,sort_keys=True,allow_nan=False,indent=2))
