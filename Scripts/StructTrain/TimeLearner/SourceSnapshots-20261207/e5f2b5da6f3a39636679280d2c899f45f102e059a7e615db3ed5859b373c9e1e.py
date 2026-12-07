from pathlib import Path
from datetime import datetime,timezone
import json
b=Path('C:/Projects/TimeLearnerWorker');name='windows-measured-count-frozen-new-foils-s1';c=b/'controls'/name;o=b/'jobs'/name;v=dict(observed_utc=datetime.now(timezone.utc).isoformat(),job=name)
for n in ('state.json','previous-replay-closure.json','orchestration-terminal.json','orchestration-exception.json','prepare-result.json','prepared-condition-commit.json'):
 if(c/n).exists():v[n]=json.loads((c/n).read_bytes())
for n in ('process-result.json','terminal.json','exception.json','process/owned-process.json'):
 if(o/n).exists():v['output/'+n]=json.loads((o/n).read_bytes())
v['native_trial_files']=len(list((o/'native').glob('trial-*.json')))
print(json.dumps(v,allow_nan=False))
