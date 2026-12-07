from pathlib import Path
import json
b=Path('C:/Projects/TimeLearnerWorker');p=b/'jobs/native-four-owner-profiles-dl5/native-gate/native';rows=[]
for f in p.glob('*_owner_recognition_state.json'):
 prefix=f.name.removesuffix('_owner_recognition_state.json');obs=json.loads((p/(prefix+'_frozen_trial_0.json')).read_bytes());rows.append(dict(name=prefix,begin=obs['begin'],end=obs['end'],frequency_hz=obs['frequency_hz'],complete=obs['complete'],samples=len(obs['samples'])))
print(json.dumps(dict(rows=rows)))
