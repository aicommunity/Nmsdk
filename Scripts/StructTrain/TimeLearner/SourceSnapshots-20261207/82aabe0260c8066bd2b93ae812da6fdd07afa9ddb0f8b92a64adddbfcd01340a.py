from pathlib import Path
import json
p=Path('C:/Projects/TimeLearnerWorker/controls/Classic-candidate-cap-pair-dp17/conditions.json');v=json.loads(p.read_bytes());c=v['cases']['8'];r=dict(root_keys=list(v),case_keys=list(c),case={k:x for k,x in c.items()if k!='artifacts'})
if 'artifacts'in c:r['artifacts']={k:dict(keys=list(x),role=x.get('role'),payload_keys=list(x.get('payload',{})))for k,x in c['artifacts'].items()}
print(json.dumps(r))
