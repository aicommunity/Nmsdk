from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import json,sys
B=Path('/home/user/timelearner-refactor');C=B/'requests/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4';q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation,score_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.runtime import file_record
D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner')/C.name;rows=[]
for name in q['cases']:
 N=D/(name+'-frozen-test')/'native';job=json.loads((N/'job.json').read_bytes());model=job['source_model_data'];spec,obs=load_physical_model_data_evaluation(N/'evaluation.json');metrics=score_physical_model_data_evaluation(spec,obs,model);assert metrics['validity']=='valid';timing=summarize_trial_timing(spec,obs,metrics);target=next(o for o in obs if o['label']=='target');rows.append(dict(case=name,parameters=model['parameters'],model_revision=model['model_revision'],threshold=metrics['effective_threshold'],counts=metrics['pooled_counts'],target_stimulus_times=target['stimulus_times'],target_spike_times=target['spike_times'],target_first_event_minus_last_input=(min(target['spike_times'])-max(target['stimulus_times']))if target['spike_times']else None,timing=timing,source_execution=file_record(N/'execution.json')))
print(json.dumps(dict(cases=rows,new_Native_calls=0,source_request=file_record(C/'request.json'),runtime=q['runtime'],runtime_sha256=q['runtime_sha256'],sdk=q['sdk'],source_Train_evidence_not_reclassified=True)))
'''
r=remote('Elder-Rs-pair-actual-physics-and-timing','11',s,timeout=55);print(json.dumps([dict(case=x['case'],parameters=x['parameters'],counts={k:x['counts'][k]for k in ['TP','FP','FN','TN']},target_event_minus_last_input=x['target_first_event_minus_last_input'],stimulus_times=x['target_stimulus_times'],spike_times=x['target_spike_times'])for x in r['cases']]))
