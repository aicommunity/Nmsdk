"""Recheck the public wiring hashes independently from the Qt importer."""
from worker import *
base=Path(sys.argv[1])
docs=root/'Docs/GUI/NeuronLab'
checks=json.loads((base/'checks.json').read_bytes())
for folder in sys.argv[2:]:
    patch=json.loads((Path(folder)/'checks.json').read_bytes())
    checks=[row for row in checks if row['id'] not in {r['id'] for r in patch}]+patch
assert len(checks)==272
(docs/'checks.json').write_text(json.dumps(checks,indent=2))
for k in sorted(set(x['id'] for x in checks)):
    group=[x for x in checks if x['id']==k]
    if len(set(x.get('sha') for x in group))!=1 or not all(x.get('finite') and x['width']>2 and not any(x['signals'].values()) for x in group): print('review',k)
out=[]
for case in csvrows(audit/'Results/Wiring-Replay.csv'):
    name,key=case['project'],case['key']
    location=base/('Article2022' if name.startswith('Fig') else 'ModelComparison')/name/case['cycle']
    cols=json.loads((location/'trace.json').read_bytes())['columns']
    data=np.memmap(location/'trace.bin','<f8',mode='r').reshape(-1,len(cols))
    keys=[i for i,n in enumerate(cols) if n==key or n.startswith(key+'[')]
    if name.startswith('Fig') and len(keys)*int(case['samples'])!=int(case['values']): keys.insert(0,cols.index('PGenerator.Output'))
    y=data[:int(case['samples']),keys]
    ha=hashlib.sha256(y.tobytes()).hexdigest()
    out.append(dict(project=name,key=key,cycle=case['cycle'],n=y.size,expected=case['values'],hash=ha,reference=case['reference_sha256'],match=ha==case['reference_sha256']))
with (docs/'Wiring.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,out[0].keys());w.writeheader();w.writerows(out)
bad=[r for r in out if not r['match']]
print(len(out),len(bad),bad[:1])
