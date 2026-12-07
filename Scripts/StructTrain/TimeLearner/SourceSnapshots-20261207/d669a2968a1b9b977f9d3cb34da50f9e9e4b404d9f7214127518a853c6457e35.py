from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor/readbacks');r={}
for j in ['stockgen-ns-classic-m40-20261130','stockgen-ns-branch-m40-20261130']:
 S=json.loads((B/j/'train/native/train_stopped_summary.json').read_bytes());h=S['historical_summary'];c=h['candidates'];r[j]=dict(summary_types={k:type(v).__name__ for k,v in S.items()},terminal_policy=S.get('terminal_policy'),candidates_type=type(c).__name__,candidates_count=len(c)if hasattr(c,'__len__')else c,candidate_keys=list(c[0])if type(c)is list and c else None,configuration=h['runtime_plan']['search'],accepted_parameters=h.get('accepted_parameters'),actual_parameters=h.get('actual_parameters'))
print(json.dumps(r))
'''
print(json.dumps(remote('baseline-Ns-training-summary-contract2','17',s))[:11500])
