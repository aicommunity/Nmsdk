"""Inputs for D375. No recognition rows."""
from pathlib import Path
import json
def load(path):return json.loads(Path(path).read_bytes())
f=load('C26/D-first/training.json')
m=json.loads(f['model'])
r=m['request']
j=load('C26/D-first/D-first-train.json')
assert j['train'] and not j['inputs'] and j['target']==r['ticks']
assert m['selected_baseline']==8 and len(j['calibration'])==16 and 'tip' not in r
print(*r['ticks'])
print(r['site'],r['length'],r.get('middle_contacts',2),r['resistance'],r['shared_resistance'],
      r['middle_scale'],r['distal_scale'],m['threshold'])
for row in j['calibration']:print(*row)
