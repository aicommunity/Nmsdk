from pathlib import Path
from datetime import datetime,timezone
import json
b=Path('C:/Projects/TimeLearnerWorker');name='windows-measured-count-predecessor-matrix-e1';c=b/'controls'/name;o=b/'jobs'/name;v=dict(observed_utc=datetime.now(timezone.utc).isoformat(),job=name)
for n in ('state.json','owner.json','previous-job-closure.json','sealed-matrix-commit.json','orchestration-terminal.json','orchestration-exception.json'):
 if(c/n).exists():v[n]=json.loads((c/n).read_bytes())
v['prepared_cases']=len(list((c/'cases').glob('*/specification.json')))
v['completed_cases']=[]
for p in (o/'workers').glob('*/closed-case.json'):
 r=json.loads(p.read_bytes());v['completed_cases'].append(dict(id=r['id'],counts=r['terminal']['counts']))
for p in (c/'cases').glob('*/specification.json'):
 s=json.loads(p.read_bytes());leaf=Path(s['output']);r=dict(case=p.parent.name,trial_files=len(list((leaf/'native').glob('trial-*.json'))))
 owner=leaf/'process/owned-process.json'
 if owner.exists():r['native_owner']=json.loads(owner.read_bytes())
 if owner.exists()and not(leaf/'process-result.json').exists():v['active_case']=r
print(json.dumps(v,allow_nan=False))
