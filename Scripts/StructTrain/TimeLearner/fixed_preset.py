"""One fixed resistance ablation and one fixed C20R stem preset."""
from pathlib import Path
import json

prior=json.loads(Path('C20R/A-edges/training.json').read_bytes())
r=json.loads(prior['model'])['request']
print(r['gain'],r['turn_on'])
for name in ['C20','C26','C27']:
    j=json.loads(Path(name+'/D-S/D-S-train.json').read_bytes())
    assert j['train'] and not j['inputs'] and not j['model'] and len(j['calibration'])==16
    print(name)
    for row in [j['target'],*j['calibration']]:print(*row)
