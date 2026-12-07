from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json
B=Path('/media/user/Data/TimeLearnerRefactor/readbacks');r={}
for j in ['stockgen-ns-classic-m40-20261130','stockgen-ns-branch-m40-20261130']:
 S=json.loads((B/j/'train/native/train_stopped_summary.json').read_bytes());h=S['historical_summary'];c=h['candidates'];r[j]=dict(terminal_policy=S.get('terminal_policy'),terminal_event={k:x for k,x in S.get('terminal_event',{}).items()if k in ['actual_model_epoch','search_terminal_epoch','search_terminal_parameters','selected_epoch','selected_parameters','rollback_attempted','rollback_succeeded','fresh_all_input_verification']},configuration=h['runtime_plan']['search'],candidates_type=type(c).__name__,candidates_count=len(c)if hasattr(c,'__len__')else c,candidate_keys=list(c[0])if type(c)is list and c else None,candidate_example={k:v for k,v in c[0].items()if k not in ['neuron_identity','dataset_identity','initial_condition','observation']}if type(c)is list and c else None,accepted_parameters=h.get('accepted_parameters'),actual_parameters=h.get('actual_parameters'))
print(json.dumps(r))
'''
print(json.dumps(remote('baseline-Ns-training-summary-contract','17',s))[:11500])
