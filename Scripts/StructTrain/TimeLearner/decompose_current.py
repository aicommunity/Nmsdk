"""Reproduce the observed C26 false response. Never select or modify a fit."""
from pathlib import Path
import json
def load(p):return json.loads(Path(p).read_bytes())
jobs=[]
for m in ('D-first','A-coupled'):
    folder=Path('C26')/m
    v=load(folder/'result.json')
    assert v['complete'] and v['cold_equal']
    jobs.append(v)
x,y=jobs
target,=[r for r in x['classified'] if r['kind']=='target']
foil,=[r for r in x['classified'] if r['kind']!='target' and r['spikes']]
assert target['spikes']==[544] and foil['spikes']==[541] and foil['kind']=='other'
assert y['false_positives']==0 and y['target']['spikes']==[632]
assert [r['ticks'] for r in x['classified']]==[r['ticks'] for r in y['classified']]
print(*target['ticks'])
print(*foil['ticks'])
d,a=[json.loads(load('C26/'+m+'/training.json')['model']) for m in ['D-first','A-coupled']]
b=d['request']
assert 'tip' not in b and 'branch_counts' not in b
print(b['site'],b['length'],b.get('middle_contacts',2),b['resistance'],b['shared_resistance'],
      b['middle_scale'],b['distal_scale'],d['threshold'])
c=a['request']
assert c['synapse_ohms']==[86000000]*4
print(*c['unit_links'],c['gain'],c['turn_on'],a['threshold'])
