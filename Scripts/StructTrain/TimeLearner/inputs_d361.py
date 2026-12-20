import json
from pathlib import Path
def data(f):return json.loads(Path(f).read_bytes())
new=data('D358/D-scale/result.json')
old=data('C20R/D-pair/result.json')
bad,=[r for r in new['classified'] if r['kind']!='target' and r['spikes']]
assert bad['kind']=='other' and new['false_positives']==1
assert all(x['ticks']==y['ticks'] for x,y in zip(new['classified'],old['classified'],strict=True))
assert not old['false_positives']
g=data('D358/guard/plan.json')['ticks']
assert g==data('C20R/guard/plan.json')['ticks']
for ticks in (next(r['ticks'] for r in new['classified'] if r['kind']=='target'),bad['ticks'],g):print(*ticks)
for root in ('D358/D-scale','C20R/D-pair'):
 q=json.loads(data(root+'/training.json')['model'])['request']
 assert 'tip' not in q
 print(q['site'],q['length'],q.get('middle_contacts',2),q['resistance'],q['shared_resistance'],
       q['middle_scale'],q['distal_scale'])
