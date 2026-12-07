from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/home/user/timelearner-refactor');O=B/'readbacks/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4';r={}
for n in ['terminal.json','failure.json']:
 if(O/n).is_file():r[n]=json.loads((O/n).read_bytes())
if(O/'result.json').is_file():
 v=json.loads((O/'result.json').read_bytes());r['cases']=[dict(case=x['case'],original_training_outcome=x['original_Train_outcome'],phases=[{k:y[k]for k in ['phase','execution','counts','model_revision','threshold','native_execution']if k in y}for y in x['phases']])for x in v['cases']]
else:r['finished_phase_files']=[x.name for x in O.glob('*-result.json')]
print(json.dumps(r))
'''
r=remote('Elder-Rs-pair-closed-final-readback','11',s);print(json.dumps(r)[:3800])
