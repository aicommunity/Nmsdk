"""Input for the paired controls. No test negatives are used."""
from pathlib import Path
import json
def read(p):return json.loads(Path(p).read_bytes())
for name in ('C17','C19'):
 print(name)
 t=read(name+'/D-RC/D-RC-train.json')['target']
 print(*t)
 print(*read(name+'/guard/plan.json')['ticks'])
 for m in ['D-RC','D-full']:
    r=read(name+'/'+m+'/training.json')
    q=json.loads(r['model'])['request']
    assert q['ticks']==t and 'tip' not in q
    print(q['site'],q['length'],q.get('middle_contacts',2),q['resistance'],q['shared_resistance'],
          q['middle_scale'],q['distal_scale'])
for name in ('S25/S25-N','C25'):
 job=read(name+'/A-S/A-S-train.json')
 assert job['train'] and not job['model'] and not job['inputs']
 a,b,c,d=job['target']
 print('A-'+name)
 print(a,b,c,d)
 print(a,b,c+1,d)
