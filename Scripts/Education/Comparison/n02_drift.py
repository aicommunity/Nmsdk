"""Pair the first excursion with the last matched event, without realignment."""
from campaign import csv, root, np, table, json
from collections import Counter

folder='Results/N02-frequency/'
def read(name):
    with (root/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def events(text):
    return np.fromstring(text,sep=';') if text else np.empty(0)

cases=json.loads((root/'Experiments/N02-frequency.json').read_text())['batches']
names={(b['group'],c['id']):c['cell'] for b in cases for c in b['cases']}
lookup={(g,v):k for (g,k),v in names.items()}
observed={}
for r in read(folder+'Network-Counters'):
    if not int(r['matched_rows']):continue
    s=7 if r['model']=='FFCharacteristic' else 8
    t,x,d,y,z=np.loadtxt(root/f"{folder}Counters/{s}-{r['SID']}.csv.gz",delimiter=',',skiprows=1).T
    observed[s,r['source']]=t[np.diff(x,prepend=0)>0]*1000
assert len(observed)==16
signals={}
for variant,files in [('sequential',[folder+'Comparison',folder+'Tolerance']),('midpoint',['Results/Inertia/Comparison'])]:
    for f in files:
        for r in read(f):
            g=r['group']
            if not g.startswith('FF'): continue
            cell=r['cell'] if variant=='midpoint' else lookup[g,r['cell']]
            model=int(r['series'][:3])
            mode='tight' if 'tol' in r['series'] else 'original'
            ref=events(r['matlab_events_ms'])
            if mode=='original':
                assert np.allclose(observed[model,names[g,cell]],ref,rtol=0,atol=1e-8)
            for tag,v in [(mode,ref),(variant+'_'+r['implementation']+'_'+r['cpp_Hz'],events(r['cpp_events_ms']))]:
                assert len(v)==int(r['matlab_count' if tag==mode else 'cpp_count'])
                assert np.array_equal(signals.setdefault((g,cell,tag),v),v)
assert len(signals)==160

def compare(a,b):
    common=min(len(a),len(b))
    d=b[:common]-a[:common]
    bad=np.flatnonzero(abs(d)>.25)
    first=int(bad[0]) if len(bad) else common
    ok=first==len(a)==len(b)
    return [len(a),len(b),d[0] if common else None,first,first+1 if not ok else None,
            a[first] if first<len(a) else None,b[first] if first<len(b) else None,
            d[-1] if common and len(a)==len(b) else None,
            max(abs(d)) if common and len(a)==len(b) else None,ok]

assert compare(np.array([1.,2.]),np.array([1.25,2.26]))[3]==1
assert compare(np.array([1.]),np.array([1.,2.]))[4]==2
rows=[]
for g,cell in names:
    def add(a,b):
        rows.append([g,cell,names[g,cell],a,b,*compare(signals[g,cell,a],signals[g,cell,b])])
    add('original','tight')
    for method in ('sequential','midpoint'):
        for rate in ('8000','32000'):
            native=method+'_PulseLib_'+rate
            article=method+'_NArticleNeuron_'+rate
            add(native,article)
            for ref in ('original','tight'):
                add(ref,native)
                add(ref,article)
assert len(rows)==336
table(folder+'Drift','group cell source A B count_A count_B first_delta_ms prefix first_failure time_A_ms time_B_ms last_delta_ms max_delta_ms pass_events',rows)
for a,b in dict.fromkeys((r[3],r[4]) for r in rows):
    part=[r for r in rows if r[3:5]==[a,b]]
    print(a,b,sum(r[-1] for r in part),sum(r[5]==r[6] for r in part),sum(r[7]!=None and abs(r[7])>.25 for r in part))


# Independent sweep of step and solver tolerance for the sensitive cell.
from itertools import combinations
grid={}
for title in ['Events','FF50-Events']:
    for r in read('Model-History/Timing/'+title):
        if r.get('group','FF50')!='FF50' or r['case']!='L2P4': continue
        key='e'+r['reltol_exponent'] if title=='Events' else r['model']+r['Hz']
        seq=grid.setdefault(key,[])
        assert int(r['index'])==len(seq)+1
        seq.append(float(r['time_ms']))
assert len(grid)==12 and all(len(a)==99 for a in grid.values())
for key,tag in [('e3','original'),('e7','tight'),('PulseLib32000','midpoint_PulseLib_32000'),
                ('NArticleNeuron32000','midpoint_NArticleNeuron_32000')]:
    assert np.allclose(grid[key],signals['FF50','L2P4',tag],rtol=0,atol=1e-8)
pairs=[]
for a,b in combinations(grid,2):
    x,y=np.array(grid[a]),np.array(grid[b])
    d=abs(x-y)
    pairs.append([a,b,*compare(x,y),int(np.argmax(d))+1,int(sum(d>.25))])
    if a.startswith('e') and b.startswith('PulseLib'):
        print(a,b,pairs[-1][5],round(max(d),5))
table(folder+'Drift-L2P4','A B count_A count_B first_delta_ms prefix first_failure time_A_ms time_B_ms last_delta_ms max_delta_ms pass_events worst_index outside',pairs)
