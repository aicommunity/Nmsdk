"""D450, A377. Paired first assignments plus explicit bounds on known cases."""
from pathlib import Path
import csv
import hashlib
import json
from statistics import median
import sys

TASKS=['S25-N']+['C'+str(i) for i in range(16,33) if i!=28]
BASE=('D-S','D-RC','D-full','A-S','A-RC','A-full')
PAIRS=[('D-S','D-RC'),('D-RC','D-full'),('A-S','A-RC'),('A-RC','A-full'),
       ('D-S','A-S'),('D-RC','A-RC'),('D-full','A-full')]


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def first(base):
    old=read(base/'C32/first_attempts.json')
    t=read(base/'C32/tolerance.json')['rows']
    assert set(TASKS)==set(old['designs'])==set(t)
    info={}
    for k in TASKS:
        root=base/('S25/S25-N' if k=='S25-N' else k)
        exp=read(root/'experiment.json')
        assert exp['design']==old['designs'][k] and exp['binary']==old['builds'][k]
        info[k]={}
        same=None
        for m in BASE:
            folder=root/m
            fit=read(folder/'training.json')
            a=t[k][m]
            if fit['error']:
                assert a['error']==fit['error'] and not (folder/'result.json').exists()
                info[k][m]=None
                continue
            r=read(folder/'result.json')
            assert sha(folder/'result.json')==a['source'] and r['protocol']==exp['design']
            assert fit['proof']['threshold']==a['threshold'] and fit['sha']==r['admission']
            assert r['cold_equal'] and r['complete'] and fit['windows']==51
            rows=r['classified']
            assert len(rows)==33 and len({tuple(z['ticks']) for z in rows})==33
            panel=[(z['kind'],z['ticks']) for z in rows]
            if same is None:same=panel
            assert same==panel
            pos,=[z for z in rows if z['kind']=='target']
            assert pos['spikes']==[a['onset']] and a['onset']>=520
            fp=sum(bool(z['spikes']) for z in rows if z is not pos)
            assert fp==r['false_positives']==a['errors']
            info[k][m]=dict(fp=fp,tick=a['onset'],threshold=a['threshold'],
                            rise=a['rise'],fall=a['fall'],symmetric=a['symmetric'],
                            decisions=[int(bool(x['spikes'])) for x in rows],source=a['source'])
    for m in BASE:
        have=[row[m] for row in info.values() if row[m]]
        v=old['methods'][m]
        assert v['attempts']==17 and v['admitted']==len(have)
        assert v['correct_runs']==sum(x['fp']==0 for x in have) and v['fp']==sum(x['fp'] for x in have)
    return info


def delta(values):
    a=[v if abs(v)>1e-7 else 0 for v in values]
    return dict(median=median(a) if a else None,positive=sum(v>0 for v in a),
                equal=a.count(0),negative=sum(v<0 for v in a))


def paired(info,left,right):
    a={k:r[left] for k,r in info.items() if r[left]}
    b={k:r[right] for k,r in info.items() if r[right]}
    both=sorted(a.keys()&b.keys())
    correct=lambda d:{k for k,v in d.items() if v['fp']==0}
    changes={k:[i for i,(p,q) in enumerate(zip(a[k]['decisions'],b[k]['decisions'],strict=True))
                if p!=q] for k in both}
    return dict(left=left,right=right,common=both,extra=sorted(b.keys()-a.keys()),
                lost=sorted(a.keys()-b.keys()),gained_correct=sorted(correct(b)-correct(a)),
                lost_correct=sorted(correct(a)-correct(b)),differences={k:v for k,v in changes.items() if v},
                common_negatives=32*len(both),
                margins={m:delta([b[k][m]-a[k][m] for k in both])
                         for m in ('tick','threshold','rise','fall','symmetric')})


def known(base,info):
    prior=read(base/'D447/summary.json')
    data=prior['matrix']
    assert set(data)==set(TASKS)
    result={}
    for kind,rule in [('D',18),('A',8)]:
        key=kind+'-policy'
        missing=[]
        refused=[]
        pure=[]
        adjusted=[]
        for k in TASKS:
            z=data[k][key]
            if z['status']=='refused':
                refused.append(k)
                continue
            structural=z['choice']==rule
            if structural:assert z['parameters']['non_nominal']==0
            if z['status']=='forecast_only':
                assert structural and z['fp'] is None and 'record' not in z
                missing.append(k)
                continue
            path=z.get('matched',z['origin'])
            f=base/path/'result.json'
            r=read(f)
            assert sha(f)==z['record'] and r['complete'] and r['cold_equal']
            assert r['false_positives']==z['fp']==0 and r['target']['spikes']==[z['onset']]
            (pure if structural else adjusted).append(k)
        have=len(adjusted)+len(pure)
        assert len(refused)+have+len(missing)==len(TASKS)
        baseline={m:[k for k in TASKS if info[k][m] and not info[k][m]['fp']]
                  for m in BASE if m.startswith(kind)}
        intervals={'structural':[len(pure),len(pure)+len(missing)],
                   'complete':[have,have+len(missing)]}
        assert intervals['complete']==prior['summary'][key]['correct_range']
        diff={label:{m:[v-len(w) for v in values] for m,w in baseline.items()}
              for label,values in intervals.items()}
        result[key]=dict(structural_records=pure,other_records=adjusted,missing=missing,
                         refused=refused,first_correct=baseline,bounds=intervals,
                         differences=diff)
    return result


def compare(base,tmp):
    info=first(base)
    pairs=[paired(info,*p) for p in PAIRS]
    columns=['left','right','common','common_negatives','extra','lost','gained_correct','lost_correct',
             'differences','median_ticks','median_symmetric_ppm']
    with (tmp/'paired.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(columns)
        for q in pairs:
            writer.writerow([q['left'],q['right'],len(q['common']),q['common_negatives'],
                             *[' '.join(q[k]) for k in columns[4:8]],
                             sum(map(len,q['differences'].values())),q['margins']['tick']['median'],
                             q['margins']['symmetric']['median']])
    return dict(first=info,pairs=pairs,retrospective=known(base,info))


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
