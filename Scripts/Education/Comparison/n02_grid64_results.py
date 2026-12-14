"""Pairwise and three-way errors at 64 kHz, without reordering or shifting events."""
import json, csv, numpy as np
from itertools import combinations
from campaign import root, table
folder='Results/N02-frequency/Grid64'
dest=root/folder

def read(name):
    with (root/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

refs={}
for r in read('Results/Inertia/Comparison.csv'):
    if not r['group'].startswith('FF'): continue
    key=(r['group'],r['cell'],7 if 'tol' in r['series'] else 3)
    v=np.fromstring(r['matlab_events_ms'],sep=';') if r['matlab_events_ms'] else np.empty(0)
    assert np.array_equal(refs.setdefault(key,v),v)
assert len(refs)==32
prior={(r['cell'],int(r['trial'])):r['numeric_sha256'] for r in read('Model-History/Timing/Repeat.csv')
       if int(r['Hz'])==64000}
repeat=read(folder+'/Repeat.csv')
assert len(repeat)==32
for r in repeat:
    if r['group']=='FF50':
        assert prior[r['cell'],int(r['trial'])]==r['numeric_sha256']
rows=[]
times=[]
for b in json.loads((dest/'Grid.json').read_text())['batches']:
    group=b['group']
    for case in b['cases']:
        uid=case['id']
        with np.load(dest/f'{group}-{uid}-64000.npz') as data:
            t=data['end_s']-1/64000
            def events(mask,offset):
                return 1000*(t[mask]+offset[mask])
            p=events(data['on_s']>=0,data['on_s'])
            a=events(data['ref_event']>0,data['ref_offset_s'])
            edges=np.flatnonzero(np.diff(data['level'],prepend=0)>.5)
            assert np.array_equal(edges,np.flatnonzero(data['on_s']>=0))
            level=len(edges)
        for model,train in [('PulseLib',p),('NArticleNeuron',a)]:
            assert np.all(np.diff(train)>0)
            for i,x in enumerate(train,1): times.append([group,uid,model,i,x])
        for e in [3,7]:
            m=refs[group,uid,e]
            assert len(m)==len(p)==len(a),(group,uid,len(m),len(p),len(a))
            diffs=[np.abs(x-y) for x,y in combinations([m,p,a],2)]
            maxima=[max(d,default=0.) for d in diffs]
            freq=[1000/np.mean(np.diff(x)) for x in [m,p,a]] if len(m)>1 else []
            rel=100*(max(freq)/min(freq)-1) if freq else None
            peak=max(maxima)
            ok=peak<=.25 and (rel is None or rel<=1)
            rows.append([group,uid,e,len(m),len(p),len(a),level,
                         *[x if len(m) else None for x in maxima],rel,ok])
assert len(rows)==32
table(folder+'/Events','group cell model index ms',times)
table(folder+'/Comparison','group cell e matlab native reference level matlab_native_ms matlab_reference_ms native_reference_ms spread_Hz_pct pass',rows)
for e in [3,7]:
    subset=[r for r in rows if r[2]==e]
    print(e,sum(r[-1] for r in subset),sum(r[3] for r in subset),sum(r[6] for r in subset),
          max(r[10] or 0 for r in subset),max(subset,key=lambda r:max(r[7:10]) if r[3] else 0))
